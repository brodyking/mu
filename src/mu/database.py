#  _   _
# | | | | mu
# | |_| | (c) 2026 all rights reserved
# | ._,_| https://github.com/brodyking/mu
# |_|

"""
The SQLite layer underneath `mu.api.Api`.

`Database` owns the connection, creates the tables the first time a library is
opened, and checks the schema version on every open. Most code never needs it
directly: reach it through `mu.api.Api.db` when you want raw SQL access, such
as for a one-off report.

The library uses three tables:

- `tracks` has one row per MP3, with its tags, play count and favorite flag.
- `playlists` has one row per playlist.
- `playlist_tracks` links the two and stores each track's position.

Connections use WAL mode with a 5 second busy timeout, so a running `mutui` or
`muweb` and a separate script can use the same library at the same time.
"""

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path


class Database:
    """
    A connection to one library's SQLite database.

    `Database` is thread safe. A single connection is shared between threads
    and guarded by a lock, which is what lets `mutui` play audio on one
    thread while the interface queries on another.

    Use it as a context manager to close the connection when you're done:

    ```python
    with Database() as db:
        rows = db.query("SELECT COUNT(*) FROM tracks")
    ```
    """

    SCHEMA = 2
    """The database layout version this code expects. It is stored in SQLite's
    `user_version`, and opening a library with a different version raises
    `ValueError`."""

    SEARCHABLE: dict[str, set[str]] = {
        "playlists": {"id", "title", "description"},
        "tracks": {
            "id",
            "favorite",
            "title",
            "artist",
            "album",
            "plays",
            "time",
            "dateadded",
            "tracknumber",
            "albumartist",
            "discnumber",
            "genre",
            "date",
            "filepath",
            "filename",
            "albumart",
        },
    }
    """The columns that query terms may use, per table. A term that names any
    other column is rejected, which also keeps column names in generated SQL
    safe."""

    NUMERIC_SORT_COLS = {"id", "favorite", "plays", "tracknumber", "discnumber"}
    """Track columns that sort as numbers instead of text, so 10 comes after
    9."""

    DEFAULT_TRACK_ORDER = """
        ORDER BY artist COLLATE NOCASE,
                album COLLATE NOCASE,
                CAST(discnumber AS INTEGER),
                CAST(tracknumber AS INTEGER)
    """
    """The `ORDER BY` clause used when no sort is requested: artist, album,
    disc, then track number."""

    def __init__(
        self,
        db_path: Path | None = None,
        source_path: Path | None = None,
        albumart_path: Path | None = None,
    ) -> None:
        """
        Open a library's database, creating the folders and tables if needed.

        Args:
            db_path: The SQLite database file. Defaults to `~/Music/mu/mu.db`.
            source_path: The folder that holds the MP3s. Defaults to
                `~/Music/mu/source/`.
            albumart_path: The folder that holds cover art. Defaults to
                `~/Music/mu/albumart/`.

        Raises:
            ValueError: If the database has a different `SCHEMA` version.
            RuntimeError: If the system's SQLite is older than 3.35.
        """

        self.db_path = (
            Path(Path.home() / "Music" / "mu" / "mu.db") if db_path is None else db_path
        )
        """The SQLite database file."""
        self.source_path = (
            Path(Path.home() / "Music" / "mu" / "source")
            if source_path is None
            else source_path
        )
        """The folder that holds the library's MP3 files."""
        self.albumart_path = (
            Path(Path.home() / "Music" / "mu" / "albumart")
            if albumart_path is None
            else albumart_path
        )
        """The folder that holds extracted cover art."""

        self.source_path.mkdir(parents=True, exist_ok=True)
        self.albumart_path.mkdir(parents=True, exist_ok=True)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self._lock = threading.RLock()

        self.connection = sqlite3.connect(
            str(self.db_path), check_same_thread=False, isolation_level=None
        )
        """The shared SQLite connection. Prefer `query` and `write`, which
        take the lock for you."""
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA journal_mode = WAL")
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("PRAGMA busy_timeout = 5000")

        try:
            self._validate_database_version()  # Check's the libraries SCHEMA
            self._create_database()  # Creates the database if it dosen't exist
        except BaseException:
            self.connection.close()
            raise

    @contextmanager
    def write(self):
        """
        Run writes in a single transaction.

        Everything inside the `with` block is committed together when it ends,
        or rolled back if it raises. Calls can be nested: an inner `write()`
        joins the outer transaction instead of starting a new one. The lock is
        held for the whole block, so keep slow work like file I/O outside it.

        For example:

        ```python
        with db.write() as conn:
            conn.execute("UPDATE tracks SET plays = 0")
        ```

        Yields:
            The `sqlite3.Connection` to run statements on.

        """
        with self._lock:
            if self.connection.in_transaction:
                yield self.connection
                return

            self.connection.execute("BEGIN")
            try:
                yield self.connection
            except BaseException:
                self.connection.execute("ROLLBACK")
                raise
            else:
                self.connection.execute("COMMIT")

    def query(self, sql: str, params: tuple = ()) -> list:
        """
        Run a read-only query.

        Args:
            sql: The SQL statement. Use `?` placeholders for values instead of
                formatting them into the string.
            params: The values for the placeholders.

        Returns:
            Every result row as a `sqlite3.Row`, which you can index by column
                name or position.
        """
        with self._lock:
            return self.connection.execute(sql, params).fetchall()

    def close(self) -> None:
        """Close the connection. The object can't be used afterwards."""
        with self._lock:
            self.connection.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def _validate_database_version(self) -> None:
        """
        Compares the database schema and the sqlite3 version. Raises RunetimeError
        """

        library_version = self.query("PRAGMA user_version")[0][0]

        if library_version != self.SCHEMA and library_version != 0:
            raise ValueError(
                f"Library version {self.SCHEMA} required, found {library_version}"
            )

        if sqlite3.sqlite_version_info < (3, 35):
            raise RuntimeError(f"SQLite 3.35+ required, found {sqlite3.sqlite_version}")

    def _create_database(self) -> None:
        """
        Creates tables if they are not found, sets the pragma version.
        """

        with self.write() as conn:
            # Create tracks table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS "tracks" (
                    "id"	INTEGER NOT NULL UNIQUE,
                    "favorite" INT DEFAULT 0,
                    "title"	TEXT,
                    "artist"	TEXT,
                    "album"	TEXT,
                    "plays" INT DEFAULT 0,
                    "time" TEXT,
                    "dateadded" TEXT,
                    "tracknumber"	INTEGER,
                    "albumartist"	TEXT,
                    "discnumber"	INTEGER,
                    "genre"	TEXT,
                    "date"	TEXT,
                    "filepath" TEXT UNIQUE,
                    "filename" TEXT,
                    "albumart" TEXT,
                    PRIMARY KEY("id" AUTOINCREMENT))
            """)
            # Create playlists table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS "playlists" (
                    "id" INTEGER NOT NULL UNIQUE,
                    "title" TEXT NOT NULL UNIQUE,
                    "description" TEXT,
                    PRIMARY KEY("id" AUTOINCREMENT)
                )
            """)
            # Create playlist_tracks table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS "playlist_tracks" (
                    "playlist_id" INTEGER NOT NULL REFERENCES playlists(id),
                    "track_id"    INTEGER NOT NULL REFERENCES tracks(id),
                    "position"    INTEGER NOT NULL,
                    "date_added"  TEXT DEFAULT (datetime('now')),
                    PRIMARY KEY (playlist_id, track_id)
                );
            """)
            # Set SCHEMA
            conn.execute(f"PRAGMA user_version = {self.SCHEMA}")
