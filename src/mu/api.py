#  _   _
# | | | | mu
# | |_| | (c) 2026 all rights reserved
# | ._,_| https://github.com/brodyking/mu
# |_|

"""
The public interface to a µ library.

`Api` is the class you work with. It wraps a `mu.database.Database` and turns
µ query terms into SQL, so you can search, sort, import, favorite and build
playlists without writing any SQL yourself. The `mu` CLI, `mutui` and `muweb`
are all thin layers over this class.

See the `mu` overview for the query syntax and a quick-start example.
"""

from collections.abc import Iterator
from pathlib import Path
from typing import Literal

from mu.database import Database
from mu.file import copy_file_to_source, read_metadata
from mu.models import Album, Artist, Playlist, Track


class Api:
    """
    A handle on one µ library.

    Creating an `Api` opens the library's database, creating the folders and
    tables on first use, and every method then works against that library.
    Reads return dictionaries keyed by id. Methods that change the library
    return the updated objects. Methods that take a `*_term` argument accept µ
    query syntax, which is described in the `mu` overview, and raise
    `ValueError` if the term is malformed.

    For example:

    ```python
    from mu.api import Api

    api = Api()
    for track in api.get_tracks("favorite=1").values():
        print(track.title)
    ```
    """

    db: Database
    """The underlying database, for when you need raw SQL."""

    def __init__(
        self,
        db_path: Path | None = None,
        source_path: Path | None = None,
        albumart_path: Path | None = None,
    ):
        """
        Open a library, creating it if it doesn't exist yet.

        Args:
            db_path: The SQLite database file. Defaults to `~/Music/mu/mu.db`.
            source_path: The folder that holds your MP3s. Defaults to
                `~/Music/mu/source/`.
            albumart_path: The folder that holds extracted cover art. Defaults
                to `~/Music/mu/albumart/`.

        Raises:
            ValueError: If the database was made by an incompatible version of
                µ.
            RuntimeError: If the system's SQLite is older than 3.35.
        """
        self.db = Database(db_path, source_path, albumart_path)

    def scan_source_folder(self, batch_size: int = 100) -> Iterator[dict]:
        """
        Re-read every MP3 in the source folder and bring the library up to date.

        Run this after you edit tags in another program or drop files into the
        source folder by hand. Files already in the library get their metadata
        refreshed. New files are added unless they duplicate an existing track,
        meaning the same title, artist and album (ignoring case). Play counts and
        favorites are kept.

        Nothing happens until you iterate over the result. Writes are committed
        in batches, so records arrive in groups of up to `batch_size`.

        Args:
            batch_size: How many files to commit per database transaction.

        Yields:
            One progress record per file, after its batch has been committed.
                The record has these keys:

                - `ok` (bool): False if the file couldn't be read or saved.
                - `count` (int): this file's position, starting at 1.
                - `total` (int): the number of files being processed.
                - `filename` (str): the file's name.
                - `error` (str | None): what went wrong, if `ok` is False.
                - `skipped` (bool): True if the file was a duplicate.
        """
        files = sorted(
            p
            for p in self.db.source_path.rglob("*")
            if p.is_file() and p.suffix.lower() == ".mp3"
        )
        yield from self._ingest(files, batch_size)

    def import_media(self, path: str | Path, batch_size: int = 10) -> Iterator[dict]:
        """
        Copy MP3s into the library and add them to the database.

        Files are copied into the source folder under `Artist/Album/`, so the
        originals are left where they are. A file that duplicates a track
        already in the library, meaning the same title, artist and album, is
        skipped and never copied. Like `scan_source_folder`, this does nothing
        until you iterate over it.

        For example:

        ```python
        for result in api.import_media("/Volumes/USB/Music"):
            if not result["ok"]:
                print(f"{result['filename']}: {result['error']}")
        ```

        Args:
            path: An MP3 file, or a folder that is searched recursively for
                MP3s. Other file types are ignored. `~` is not expanded, so use
                `Path.expanduser()` first if you need it.
            batch_size: How many files to commit per database transaction.

        Yields:
            One progress record per file, with the same keys as
                `scan_source_folder`. If `path` is neither a folder nor an MP3,
                nothing is yielded.

        """
        path = Path(path).resolve()

        if path.is_dir():
            files = sorted(
                p for p in path.rglob("*") if p.is_file() and p.suffix.lower() == ".mp3"
            )
        elif path.is_file() and path.suffix.lower() == ".mp3":
            files = [path]
        else:
            return  # not a dir, not an mp3 — nothing to do

        yield from self._ingest(files, batch_size, copy_to_source=True)

    def get_tracks(
        self,
        tracks_term: str | None = None,
        order_by: Literal[
            "artist",
            "album",
            "date",
            "dateadded",
            "id",
            "plays",
            "genre",
            "title",
            "time",
            "cancel",
            "shuffle",
            "reset",
        ]
        | None = None,
        descending: bool = False,
        only_favorited: bool = False,
    ) -> dict[int, Track]:
        """
        Find tracks, optionally filtered and sorted.

        With no arguments this returns the whole library, sorted by artist,
        then album, disc and track number.

        Args:
            tracks_term: A track query such as `"artist=Pink Floyd"`. Leave it
                out to get every track.
            order_by: A track column to sort by, such as `"plays"`, `"title"`
                or `"date"`. Numbers sort numerically and text ignores
                case. Missing values always come last. The values `"cancel"`,
                `"shuffle"` and `"reset"` are sort menu commands in `mutui`, not
                columns, and raise `ValueError` here.
            descending: Reverse the sort order. Has no effect without
                `order_by`.
            only_favorited: Only return favorited tracks.

        Returns:
            Matching tracks keyed by id, in sorted order.

        Raises:
            ValueError: If the term is malformed or `order_by` isn't a column.
        """
        ordering = self._build_sql_order(
            order_by, descending
        )  # always includes "ORDER BY"
        select = "SELECT * FROM tracks "
        if tracks_term:
            where, values = self._build_sql_where(tracks_term, "tracks")
            where = (
                f"WHERE (favorite = 1 AND ({where}))"
                if only_favorited
                else f"WHERE {where}"
            )
            rows = self.db.query(select + where + ordering, values)
        else:
            where: str = " WHERE (favorite = 1)" if only_favorited else ""
            rows: list = self.db.query(select + where + ordering)
        return {t.id: t for t in (Track(row) for row in rows)}

    def get_tracks_by_ids(self, ids: list[int]) -> dict[int, Track]:
        """
        Fetch tracks by id.

        This is faster than building a long `id=1,id=2,...` term, and it works
        with any number of ids. It's useful for restoring a saved queue.

        Args:
            ids: Track ids. Duplicates are fine, and ids that don't exist are
                ignored.

        Returns:
            The tracks that were found, keyed by id. The order is not
                guaranteed, so reorder them yourself if it matters.
        """
        result: dict[int, Track] = {}
        unique = list(dict.fromkeys(ids))
        chunk_max = 900
        for i in range(0, len(unique), chunk_max):
            chunk = unique[i : i + chunk_max]
            placeholders = ",".join("?" * len(chunk))
            rows = self.db.query(
                f"SELECT * FROM tracks WHERE id IN ({placeholders})", tuple(chunk)
            )
            for row in rows:
                track = Track(row)
                result[track.id] = track
        return result

    def get_albums(self, tracks_term: str | None = None) -> dict[tuple, Album]:
        """
        Group tracks into albums.

        An album is every track that shares an album artist and an album
        title. Tracks missing either tag are left out. Within an album, tracks
        are sorted by disc and track number.

        Args:
            tracks_term: A track query. Albums are built from the matching
                tracks only, so `"genre=Jazz"` gives you just the jazz tracks
                of each album that has any.

        Returns:
            Albums keyed by `(albumartist, title)`, sorted by album artist and
                then title.

        Raises:
            ValueError: If the term is malformed.
        """
        ordering = """
            ORDER BY albumartist COLLATE NOCASE,
                    album COLLATE NOCASE,
                    CAST(discnumber AS INTEGER),
                    CAST(tracknumber AS INTEGER)
        """
        select = "SELECT * FROM tracks"
        if tracks_term:
            where, values = self._build_sql_where(tracks_term, "tracks")
            where = f" WHERE {where}"
            rows = self.db.query(select + where + ordering, values)
        else:
            rows = self.db.query(select + ordering)

        albums: dict[tuple[str, str], Album] = {}
        for row in rows:
            track: Track = Track(row)
            if not track.album or not track.albumartist:
                continue
            key: tuple[str, str] = (track.albumartist, track.album)
            if key not in albums:
                albums[key] = Album(
                    title=track.album, albumartist=track.albumartist, tracks=[]
                )
            albums[key].tracks.append(track)
        return albums

    def get_artists(
        self, tracks_term: str | None = None, only_albumartists: bool = False
    ) -> dict[str, Artist]:
        """
        Group tracks by artist.

        Args:
            tracks_term: A track query. Artists are built from the matching
                tracks only.
            only_albumartists: Group by the album artist tag instead of the
                track artist. This keeps compilations and features from
                creating an artist entry for every guest.

        Returns:
            Artists keyed by name, sorted by name. Tracks with a blank artist
                are left out.

        Raises:
            ValueError: If the term is malformed.
        """
        column = "albumartist" if only_albumartists else "artist"
        ordering = f"""
            ORDER BY {column} COLLATE NOCASE,
                album COLLATE NOCASE,
                CAST(discnumber AS INTEGER),
                CAST(tracknumber AS INTEGER)
        """
        select = "SELECT * FROM tracks"

        if tracks_term:
            where, values = self._build_sql_where(tracks_term, "tracks")
            where = f" WHERE {where}"
            rows = self.db.query(select + where + ordering, values)
        else:
            rows = self.db.query(select + ordering)

        artists: dict[str, Artist] = {}
        for row in rows:
            track = Track(row)
            name = row[column]  # the grouping name for THIS track
            if not name or not name.strip():
                continue
            if name not in artists:
                artists[name] = Artist(name=name, tracks=[])
            artists[name].tracks.append(track)
        return artists

    def get_playlists(self, playlists_term: str | None = None) -> dict[int, Playlist]:
        """
        Find playlists, along with their tracks in order.

        Args:
            playlists_term: A playlist query such as `"title=Gym"` or
                `"id=3"`. Playlist queries search `id`, `title` and
                `description`, not track columns. Leave it out to get every
                playlist.

        Returns:
            Matching playlists keyed by id, sorted by id.

        Raises:
            ValueError: If the term is malformed.
        """
        playlists: dict[int, Playlist] = {}
        ordering = " ORDER BY id, title COLLATE NOCASE"
        select = "SELECT * FROM playlists"
        # Create playlists
        if playlists_term:
            where, values = self._build_sql_where(playlists_term, "playlists")
            where = f" WHERE {where}"
            playlist_rows = self.db.query(select + where + ordering, values)
        else:
            playlist_rows = self.db.query(select + ordering)
        for row in playlist_rows:
            playlists[row["id"]] = Playlist(
                id=row["id"],
                title=row["title"],
                description=row["description"],
                tracks=self._get_playlist_tracks(row["id"]),
            )

        return playlists

    def favorite_tracks(self, tracks_term: str) -> dict[int, Track]:
        """
        Flip the favorite flag on matching tracks.

        This toggles each track independently, so if the term matches a mix of
        favorited and unfavorited tracks, each one ends up the opposite of how
        it started.

        Args:
            tracks_term: A track query, such as `"id=42"`.

        Returns:
            The changed tracks, keyed by id, with their new favorite status.

        Raises:
            ValueError: If the term is malformed.
        """
        where, values = self._build_sql_where(tracks_term, "tracks")
        with self.db.write() as conn:
            rows = conn.execute(
                "UPDATE tracks SET favorite = 1 - favorite WHERE "
                + where
                + " RETURNING *",
                values,
            ).fetchall()

        return {t.id: t for t in (Track(row) for row in rows)}

    def increment_playcount_tracks(
        self, tracks_term: str, amount: int
    ) -> dict[int, Track]:
        """
        Add to the play count of matching tracks.

        Args:
            tracks_term: A track query, such as `"id=42"`.
            amount: How much to add. A negative number subtracts.

        Returns:
            The changed tracks, keyed by id, with their new play counts.

        Raises:
            ValueError: If the term is malformed.
        """
        where, values = self._build_sql_where(tracks_term, "tracks")
        with self.db.write() as conn:
            rows = conn.execute(
                "UPDATE tracks SET plays = plays + ? WHERE " + where + " RETURNING *",
                (amount, *values),
            ).fetchall()
        return {t.id: t for t in (Track(row) for row in rows)}

    def remove_tracks(self, tracks_term: str) -> dict[int, tuple[Track, bool]]:
        """
        Remove matching tracks from the library.

        The tracks are also taken out of every playlist, and those playlists
        are renumbered so there are no gaps. The MP3 files stay on disk, so a
        later `scan_source_folder` adds them back unless you delete the files
        too.

        Args:
            tracks_term: A track query, such as `"id=42"`.

        Returns:
            A dict mapping each matched track's id to `(track, deleted)`, where
                `deleted` is True if the row was removed. Empty if nothing
                matched.

        Raises:
            ValueError: If the term is malformed.
        """

        tracks = self.get_tracks(tracks_term)
        if not tracks:
            return {}

        tids = list(tracks.keys())
        placeholders = ",".join("?" * len(tids))
        status: dict[int, tuple[Track, bool]] = {}

        with self.db.write() as conn:
            affected = [
                r["playlist_id"]
                for r in conn.execute(
                    f"SELECT DISTINCT playlist_id FROM playlist_tracks "
                    f"WHERE track_id IN ({placeholders})",
                    tids,
                ).fetchall()
            ]
            conn.execute(
                f"DELETE FROM playlist_tracks WHERE track_id IN ({placeholders})",
                tids,
            )
            for pid in affected:
                self._renumber_playlist(conn, pid)
            for tid in tids:
                cur = conn.execute("DELETE FROM tracks WHERE id = ?", (tid,))
                status[tid] = (tracks[tid], cur.rowcount > 0)

        return status

    def create_playlist(self, title: str, description: str = "") -> Playlist:
        """
        Create an empty playlist.

        Playlist titles are unique. If a playlist with this title already
        exists, it is returned unchanged and `description` is ignored, so it's
        safe to call this repeatedly.

        Args:
            title: The playlist's name.
            description: An optional description.

        Returns:
            The new playlist, or the existing one with that title.
        """
        with self.db.write() as conn:
            playlist_row = conn.execute(
                """
                INSERT INTO playlists (title,description)
                VALUES (?,?)
                ON CONFLICT (title) DO NOTHING
                RETURNING *
                """,
                (title, description),
            ).fetchone()

            if playlist_row is None:
                playlist_row = conn.execute(
                    """
                    SELECT * FROM playlists
                    WHERE title = ?
                    """,
                    (title,),
                ).fetchone()

            playlist_id = playlist_row["id"]

        return self.get_playlists(f"id={playlist_id}")[playlist_id]

    def append_playlists(
        self, playlists_term: str, tracks_term: str
    ) -> dict[int, Playlist]:
        """
        Add tracks to the end of matching playlists.

        Tracks are added in the library's default order (artist, album, disc,
        track). A track that is already in a playlist is skipped, so a
        playlist never contains the same track twice.

        For example:

        ```python
        gym = api.create_playlist("Gym")
        gym = api.append_playlists(f"id={gym.id}", "genre:metal")[gym.id]
        print(len(gym.tracks))
        ```

        Args:
            playlists_term: A playlist query, such as `"id=3"`.
            tracks_term: A track query for the tracks to add.

        Returns:
            The matching playlists, keyed by id, with their updated tracks.

        Raises:
            ValueError: If either term is malformed.

        """
        pids: list[int] = list(self.get_playlists(playlists_term).keys())
        tids: list[int] = list(self.get_tracks(tracks_term).keys())
        with self.db.write() as conn:
            for pid in pids:
                pos = conn.execute(
                    """
                    SELECT COALESCE(MAX(position), -1) + 1
                    FROM playlist_tracks
                    WHERE playlist_id = ?
                    """,
                    (pid,),
                ).fetchone()[0]
                for tid in tids:
                    cur = conn.execute(
                        """
                        INSERT INTO playlist_tracks (playlist_id, track_id, position)
                        VALUES (?, ?, ?) ON CONFLICT DO NOTHING
                        """,
                        (pid, tid, pos),
                    )
                    if cur.rowcount:
                        pos += 1
        return self.get_playlists(playlists_term)

    def remove_from_playlist(
        self, playlists_term: str, tracks_term: str
    ) -> dict[int, Playlist]:
        """
        Take tracks out of matching playlists.

        The remaining tracks move up to close the gap. The tracks themselves
        stay in your library.

        Args:
            playlists_term: A playlist query, such as `"id=3"`.
            tracks_term: A track query for the tracks to remove.

        Returns:
            The matching playlists, keyed by id, with their updated tracks.

        Raises:
            ValueError: If either term is malformed.
        """
        pids = list(self.get_playlists(playlists_term).keys())
        tids = list(self.get_tracks(tracks_term).keys())
        if not tids:
            return self.get_playlists(playlists_term)

        placeholders = ",".join("?" * len(tids))
        with self.db.write() as conn:
            for pid in pids:
                cur = conn.execute(
                    f"DELETE FROM playlist_tracks "
                    f"WHERE playlist_id = ? AND track_id IN ({placeholders})",
                    (pid, *tids),
                )
                if cur.rowcount:  # only renumber if we removed something
                    self._renumber_playlist(conn, pid)
        return self.get_playlists(playlists_term)

    def insert_into_playlist(
        self, playlists_term: str, tracks_term: str, position: int
    ) -> dict[int, Playlist]:
        """
        Insert tracks at a specific spot in matching playlists.

        Existing tracks at and after `position` move down to make room. Tracks
        already in a playlist are skipped.

        Args:
            playlists_term: A playlist query, such as `"id=3"`.
            tracks_term: A track query for the tracks to insert.
            position: Where to insert, counting from 0. 0 puts the tracks at
                the top. Values past the end are treated as the end, and
                negative values as 0.

        Returns:
            The matching playlists, keyed by id, with their updated tracks.

        Raises:
            ValueError: If either term is malformed.
        """
        pids: list[int] = list(self.get_playlists(playlists_term).keys())
        tids: list[int] = list(self.get_tracks(tracks_term).keys())
        if not tids:
            return self.get_playlists(playlists_term)

        with self.db.write() as conn:
            for pid in pids:
                # which of the requested tracks are NOT already in this playlist
                existing = {
                    r["track_id"]
                    for r in conn.execute(
                        "SELECT track_id FROM playlist_tracks WHERE playlist_id = ?",
                        (pid,),
                    ).fetchall()
                }
                new_tids: list[int] = [t for t in tids if t not in existing]
                if not new_tids:
                    continue

                # clamp the insert point to the current length
                count = conn.execute(
                    "SELECT COUNT(*) FROM playlist_tracks WHERE playlist_id = ?",
                    (pid,),
                ).fetchone()[0]
                at = max(0, min(position, count))

                # make room: shift everything at/after `at` down by how many we'll add
                conn.execute(
                    """
                    UPDATE playlist_tracks
                    SET position = position + ?
                    WHERE playlist_id = ? AND position >= ?
                    """,
                    (len(new_tids), pid, at),
                )

                # insert the new tracks into the gap, contiguously
                conn.executemany(
                    """
                    INSERT INTO playlist_tracks (playlist_id, track_id, position)
                    VALUES (?, ?, ?)
                    """,
                    [(pid, tid, at + i) for i, tid in enumerate(new_tids)],
                )

        return self.get_playlists(playlists_term)

    def delete_playlists(self, playlists_term: str) -> dict[int, tuple[Playlist, bool]]:
        """
        Delete matching playlists.

        Only the playlists are deleted. Their tracks stay in your library.

        Args:
            playlists_term: A playlist query, such as `"id=3"`.

        Returns:
            A dict mapping each matched playlist's id to `(playlist, deleted)`,
                where `playlist` is how it looked before deletion and `deleted`
                is True if it was removed.

        Raises:
            ValueError: If the term is malformed.
        """
        status: dict[int, tuple[Playlist, bool]] = {}
        playlists: dict[int, Playlist] = self.get_playlists(playlists_term)
        pids: list[int] = list(playlists.keys())
        with self.db.write() as conn:
            for pid in pids:
                conn.execute(
                    """
                    DELETE FROM playlist_tracks
                    WHERE playlist_id = ?
                """,
                    (pid,),
                )
                cur = conn.execute(
                    """
                    DELETE FROM playlists
                    WHERE id = ?
                """,
                    (pid,),
                )
                status[pid] = (playlists[pid], cur.rowcount > 0)
        return status

    @staticmethod
    def _renumber_playlist(conn, playlist_id: int) -> None:
        """Close gaps so a playlist's positions are contiguous from 0."""
        conn.execute(
            """
            UPDATE playlist_tracks
            SET position = (
                SELECT COUNT(*) FROM playlist_tracks p2
                WHERE p2.playlist_id = playlist_tracks.playlist_id
                AND p2.position < playlist_tracks.position
            )
            WHERE playlist_id = ?
            """,
            (playlist_id,),
        )

    def _get_playlist_tracks(self, playlist_id: int) -> list[Track]:
        """
        Returns a list of tracks in a playlist, in order.
        This is a supporting method to get get_playlist() method
        and should not be used alone.
        """
        rows = self.db.query(
            """
                SELECT tracks.*
                FROM tracks
                JOIN playlist_tracks ON tracks.id = playlist_tracks.track_id
                WHERE playlist_tracks.playlist_id = ?
                ORDER BY playlist_tracks.position
            """,
            (playlist_id,),
        )
        return [Track(row) for row in rows]

    def _build_sql_where(self, term: str, table: str) -> tuple[str, tuple]:
        """
        Builds a WHERE sql statement from mu query syntax.
        Returns a tuple of the SQL string and a tuple of values.
        """

        if table not in self.db.SEARCHABLE:
            raise ValueError(f"Cannot search table {table!r}.")

        columns: set[str] = self.db.SEARCHABLE[table]

        def split_unquoted(s: str, delim: str):
            parts, buf, in_quotes = [], [], False
            for ch in s:
                if ch == '"':
                    in_quotes = not in_quotes
                    buf.append(ch)
                elif ch == delim and not in_quotes:
                    parts.append("".join(buf))
                    buf = []
                else:
                    buf.append(ch)
            parts.append("".join(buf))
            return parts

        def partition_filter(s: str) -> tuple[str, str, str]:
            col, operand, value = [], [], []
            in_col, in_quote = True, False

            for ch in s:
                if in_col:
                    if ch in [":", "="]:
                        in_col = False
                        operand.append(ch)
                    else:
                        col.append(ch)
                    continue
                if ch == '"':
                    in_quote = not in_quote
                    continue
                value.append(ch)

            column = "".join(col)

            if in_quote:
                raise ValueError("Unterminated quote in filter.")

            if not column:
                raise ValueError("No column provided.")

            if column not in columns:
                raise ValueError("Invalid column.")

            if operand == []:
                raise ValueError("Missing =/: from filter.")

            if value == []:
                raise ValueError("Value is empty")

            return ("".join(col), "".join(operand), "".join(value))

        groups = []
        values = []
        for query in split_unquoted(term, ","):
            conditions = []
            for filter in split_unquoted(query, "&"):
                col, operand, value = partition_filter(filter.strip())
                if operand == ":":
                    conditions.append(f"( {col} LIKE ? COLLATE NOCASE )")
                    values.append(f"%{value}%")
                else:
                    conditions.append(f"( {col} = ? )")
                    values.append(f"{value}")
            groups.append("(" + " AND ".join(conditions) + ")")

        sql = " OR ".join(groups)
        return sql, tuple(values)

    def _build_sql_order(
        self,
        order_by: Literal[
            "artist",
            "album",
            "date",
            "dateadded",
            "id",
            "plays",
            "genre",
            "title",
            "time",
            "cancel",
            "shuffle",
            "reset",
        ]
        | None = None,
        descending: bool = False,
    ) -> str:
        """
        Builds a safe ORDER BY clause for the tracks table.

        order_by=None  -> default library ordering (artist/album/disc/track).
        order_by=<col> -> sort by that column, validated against the
                        SEARCHABLE whitelist before interpolation.
        Nulls always sort last, in both directions.
        """
        if order_by is None:
            return self.db.DEFAULT_TRACK_ORDER

        if order_by not in self.db.SEARCHABLE["tracks"]:
            raise ValueError(f"Cannot sort by {order_by!r}.")

        if order_by in self.db.NUMERIC_SORT_COLS:
            key = f"CAST({order_by} AS INTEGER)"
        elif order_by == "time":
            key = (
                "CAST(substr(time, 1, instr(time, ':') - 1) AS INTEGER) * 60 "
                "+ CAST(substr(time, instr(time, ':') + 1) AS INTEGER)"
            )
        else:
            key = f"{order_by} COLLATE NOCASE"

        return f"ORDER BY {key} {'DESC' if descending else 'ASC'} NULLS LAST"

    def _upsert_track(self, conn, metadata: dict) -> Track:
        """
        Inserts the track, or updates it in place if filepath already exists.
        Requires: "filepath" TEXT UNIQUE
        """
        row = conn.execute(
            """
            INSERT INTO tracks (
                title, artist, album, time, tracknumber, albumartist,
                discnumber, genre, date, filepath, filename, albumart
            ) VALUES (
                :title, :artist, :album, :time, :tracknumber, :albumartist,
                :discnumber, :genre, :date, :filepath, :filename, :albumart
            )
            ON CONFLICT(filepath) DO UPDATE SET
                title       = excluded.title,
                artist      = excluded.artist,
                album       = excluded.album,
                time        = excluded.time,
                tracknumber = excluded.tracknumber,
                albumartist = excluded.albumartist,
                discnumber  = excluded.discnumber,
                genre       = excluded.genre,
                date        = excluded.date,
                filename    = excluded.filename,
                albumart    = excluded.albumart
            RETURNING *
            """,
            metadata,
        ).fetchone()
        return Track(row)

    def _dup_key(self, track) -> tuple[str, str, str]:
        """
        The (title, artist, album) key two tracks must share to count as
        duplicates. Ignores case and surrounding spaces, and treats a missing
        tag the same as an empty one. Untitled tracks use their filename in
        place of the title.
        `track` can be a metadata dict or a database row.
        """

        def clean(value) -> str:
            return str(value or "").strip().casefold()

        title = clean(track["title"]) or clean(track["filename"])
        return (title, clean(track["artist"]), clean(track["album"]))

    def _ingest(
        self,
        files: list[Path],
        batch_size: int,
        copy_to_source: bool = False,
    ) -> Iterator[dict]:
        """
        Shared by scan_source_folder and import_media.
        Duplicates (same title/artist/album, see _dup_key) are always skipped.
        A file that is already in the library is an update, not a duplicate.
        """
        total = len(files)
        batch: list[tuple[dict, dict | None]] = []

        # What's already in the library. `seen` also collects every file this
        # run accepts, so two copies in the same import are caught too.
        rows = self.db.query(
            "SELECT filepath, filename, title, artist, album FROM tracks"
        )
        known_paths: set[str] = {row["filepath"] for row in rows}
        seen: set[tuple[str, str, str]] = {self._dup_key(row) for row in rows}

        # Upserts metadata dict's from batch
        def flush() -> list[dict]:
            if not batch:
                return []
            metas: list[dict] = [m for _, m in batch if m is not None]
            if metas:
                try:
                    with self.db.write() as con:
                        for meta in metas:
                            self._upsert_track(con, meta)
                except Exception as exc:
                    for record, meta in batch:
                        if meta is not None:
                            record["ok"] = False
                            record["error"] = f"write failed: {exc}"
                            # Nothing was saved, so later copies may still import
                            seen.discard(self._dup_key(meta))
            records: list[dict] = [record for record, _ in batch]
            batch.clear()
            return records

        for count, path in enumerate(files, 1):
            record = {
                "ok": True,
                "count": count,
                "total": total,
                "filename": path.name,
                "error": None,
                "skipped": False,
            }
            meta = None
            try:
                meta = read_metadata(path, self.db.albumart_path)
                key = self._dup_key(meta)
                already_in_library = meta["filepath"] in known_paths
                # Check BEFORE copying so skipped files never land in source_path
                if key in seen and not already_in_library:
                    record["skipped"] = True
                    meta = None
                else:
                    if copy_to_source:
                        meta = copy_file_to_source(
                            path, self.db.source_path, self.db.albumart_path, meta=meta
                        )
                    # Only claim the key once the file has been read and copied
                    seen.add(key)
            except Exception as exc:
                record["ok"] = False
                record["error"] = f"read failed: {exc}"
                meta = None
            batch.append((record, meta))
            if len(batch) >= batch_size:
                yield from flush()

        yield from flush()
