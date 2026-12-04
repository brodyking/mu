# Contents

* [mu.database](#mu.database)
  * [Database](#mu.database.Database)
    * [SCHEMA](#mu.database.Database.SCHEMA)
    * [SEARCHABLE](#mu.database.Database.SEARCHABLE)
    * [NUMERIC\_SORT\_COLS](#mu.database.Database.NUMERIC_SORT_COLS)
    * [DEFAULT\_TRACK\_ORDER](#mu.database.Database.DEFAULT_TRACK_ORDER)
    * [\_\_init\_\_](#mu.database.Database.__init__)
    * [write](#mu.database.Database.write)
    * [query](#mu.database.Database.query)
    * [close](#mu.database.Database.close)

<a id="mu.database"></a>

# mu.database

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

<a id="mu.database.Database"></a>

## Database

```python
class Database()
```

A connection to one library's SQLite database.

`Database` is thread safe. A single connection is shared between threads
and guarded by a lock, which is what lets `mutui` play audio on one
thread while the interface queries on another.

Use it as a context manager to close the connection when you're done:

```python
with Database() as db:
    rows = db.query("SELECT COUNT(*) FROM tracks")
```

<a id="mu.database.Database.SCHEMA"></a>

#### SCHEMA

The database layout version this code expects. It is stored in SQLite's
`user_version`, and opening a library with a different version raises
`ValueError`.

<a id="mu.database.Database.SEARCHABLE"></a>

#### SEARCHABLE

The columns that query terms may use, per table. A term that names any
other column is rejected, which also keeps column names in generated SQL
safe.

<a id="mu.database.Database.NUMERIC_SORT_COLS"></a>

#### NUMERIC\_SORT\_COLS

Track columns that sort as numbers instead of text, so 10 comes after
9.

<a id="mu.database.Database.DEFAULT_TRACK_ORDER"></a>

#### DEFAULT\_TRACK\_ORDER

The `ORDER BY` clause used when no sort is requested: artist, album,
disc, then track number.

<a id="mu.database.Database.__init__"></a>

#### \_\_init\_\_

```python
def __init__(db_path: Path | None = None,
             source_path: Path | None = None,
             albumart_path: Path | None = None) -> None
```

Open a library's database, creating the folders and tables if needed.

**Arguments**:

- `db_path` - The SQLite database file. Defaults to `~/Music/mu/mu.db`.
- `source_path` - The folder that holds the MP3s. Defaults to
  `~/Music/mu/source/`.
- `albumart_path` - The folder that holds cover art. Defaults to
  `~/Music/mu/albumart/`.
  

**Raises**:

- `ValueError` - If the database has a different `SCHEMA` version.
- `RuntimeError` - If the system's SQLite is older than 3.35.

<a id="mu.database.Database.write"></a>

#### write

```python
@contextmanager
def write()
```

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

**Yields**:

  The `sqlite3.Connection` to run statements on.

<a id="mu.database.Database.query"></a>

#### query

```python
def query(sql: str, params: tuple = ()) -> list
```

Run a read-only query.

**Arguments**:

- `sql` - The SQL statement. Use `?` placeholders for values instead of
  formatting them into the string.
- `params` - The values for the placeholders.
  

**Returns**:

  Every result row as a `sqlite3.Row`, which you can index by column
  name or position.

<a id="mu.database.Database.close"></a>

#### close

```python
def close() -> None
```

Close the connection. The object can't be used afterwards.

