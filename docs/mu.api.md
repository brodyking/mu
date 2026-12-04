# Contents

* [mu.api](#mu.api)
  * [Api](#mu.api.Api)
    * [db](#mu.api.Api.db)
    * [\_\_init\_\_](#mu.api.Api.__init__)
    * [scan\_source\_folder](#mu.api.Api.scan_source_folder)
    * [import\_media](#mu.api.Api.import_media)
    * [get\_tracks](#mu.api.Api.get_tracks)
    * [get\_tracks\_by\_ids](#mu.api.Api.get_tracks_by_ids)
    * [get\_albums](#mu.api.Api.get_albums)
    * [get\_artists](#mu.api.Api.get_artists)
    * [get\_playlists](#mu.api.Api.get_playlists)
    * [favorite\_tracks](#mu.api.Api.favorite_tracks)
    * [increment\_playcount\_tracks](#mu.api.Api.increment_playcount_tracks)
    * [remove\_tracks](#mu.api.Api.remove_tracks)
    * [create\_playlist](#mu.api.Api.create_playlist)
    * [append\_playlists](#mu.api.Api.append_playlists)
    * [remove\_from\_playlist](#mu.api.Api.remove_from_playlist)
    * [insert\_into\_playlist](#mu.api.Api.insert_into_playlist)
    * [delete\_playlists](#mu.api.Api.delete_playlists)

<a id="mu.api"></a>

# mu.api

The public interface to a µ library.

`Api` is the class you work with. It wraps a `mu.database.Database` and turns
µ query terms into SQL, so you can search, sort, import, favorite and build
playlists without writing any SQL yourself. The `mu` CLI, `mutui` and `muweb`
are all thin layers over this class.

See the `mu` overview for the query syntax and a quick-start example.

<a id="mu.api.Api"></a>

## Api

```python
class Api()
```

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

<a id="mu.api.Api.db"></a>

#### db

The underlying database, for when you need raw SQL.

<a id="mu.api.Api.__init__"></a>

#### \_\_init\_\_

```python
def __init__(db_path: Path | None = None,
             source_path: Path | None = None,
             albumart_path: Path | None = None)
```

Open a library, creating it if it doesn't exist yet.

**Arguments**:

- `db_path` - The SQLite database file. Defaults to `~/Music/mu/mu.db`.
- `source_path` - The folder that holds your MP3s. Defaults to
  `~/Music/mu/source/`.
- `albumart_path` - The folder that holds extracted cover art. Defaults
  to `~/Music/mu/albumart/`.
  

**Raises**:

- `ValueError` - If the database was made by an incompatible version of
  µ.
- `RuntimeError` - If the system's SQLite is older than 3.35.

<a id="mu.api.Api.scan_source_folder"></a>

#### scan\_source\_folder

```python
def scan_source_folder(batch_size: int = 100) -> Iterator[dict]
```

Re-read every MP3 in the source folder and bring the library up to date.

Run this after you edit tags in another program or drop files into the
source folder by hand. Files already in the library get their metadata
refreshed. New files are added unless they duplicate an existing track,
meaning the same title, artist and album (ignoring case). Play counts and
favorites are kept.

Nothing happens until you iterate over the result. Writes are committed
in batches, so records arrive in groups of up to `batch_size`.

**Arguments**:

- `batch_size` - How many files to commit per database transaction.
  

**Yields**:

  One progress record per file, after its batch has been committed.
  The record has these keys:
  
  - `ok` (bool): False if the file couldn't be read or saved.
  - `count` (int): this file's position, starting at 1.
  - `total` (int): the number of files being processed.
  - `filename` (str): the file's name.
  - `error` (str | None): what went wrong, if `ok` is False.
  - `skipped` (bool): True if the file was a duplicate.

<a id="mu.api.Api.import_media"></a>

#### import\_media

```python
def import_media(path: str | Path, batch_size: int = 10) -> Iterator[dict]
```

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

**Arguments**:

- `path` - An MP3 file, or a folder that is searched recursively for
  MP3s. Other file types are ignored. `~` is not expanded, so use
  `Path.expanduser()` first if you need it.
- `batch_size` - How many files to commit per database transaction.
  

**Yields**:

  One progress record per file, with the same keys as
  `scan_source_folder`. If `path` is neither a folder nor an MP3,
  nothing is yielded.

<a id="mu.api.Api.get_tracks"></a>

#### get\_tracks

```python
def get_tracks(tracks_term: str | None = None,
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
               only_favorited: bool = False) -> dict[int, Track]
```

Find tracks, optionally filtered and sorted.

With no arguments this returns the whole library, sorted by artist,
then album, disc and track number.

**Arguments**:

- `tracks_term` - A track query such as `"artist=Pink Floyd"`. Leave it
  out to get every track.
- `order_by` - A track column to sort by, such as `"plays"`, `"title"`
  or `"date"`. Numbers sort numerically and text ignores
  case. Missing values always come last. The values `"cancel"`,
  `"shuffle"` and `"reset"` are sort menu commands in `mutui`, not
  columns, and raise `ValueError` here.
- `descending` - Reverse the sort order. Has no effect without
  `order_by`.
- `only_favorited` - Only return favorited tracks.
  

**Returns**:

  Matching tracks keyed by id, in sorted order.
  

**Raises**:

- `ValueError` - If the term is malformed or `order_by` isn't a column.

<a id="mu.api.Api.get_tracks_by_ids"></a>

#### get\_tracks\_by\_ids

```python
def get_tracks_by_ids(ids: list[int]) -> dict[int, Track]
```

Fetch tracks by id.

This is faster than building a long `id=1,id=2,...` term, and it works
with any number of ids. It's useful for restoring a saved queue.

**Arguments**:

- `ids` - Track ids. Duplicates are fine, and ids that don't exist are
  ignored.
  

**Returns**:

  The tracks that were found, keyed by id. The order is not
  guaranteed, so reorder them yourself if it matters.

<a id="mu.api.Api.get_albums"></a>

#### get\_albums

```python
def get_albums(tracks_term: str | None = None) -> dict[tuple, Album]
```

Group tracks into albums.

An album is every track that shares an album artist and an album
title. Tracks missing either tag are left out. Within an album, tracks
are sorted by disc and track number.

**Arguments**:

- `tracks_term` - A track query. Albums are built from the matching
  tracks only, so `"genre=Jazz"` gives you just the jazz tracks
  of each album that has any.
  

**Returns**:

  Albums keyed by `(albumartist, title)`, sorted by album artist and
  then title.
  

**Raises**:

- `ValueError` - If the term is malformed.

<a id="mu.api.Api.get_artists"></a>

#### get\_artists

```python
def get_artists(tracks_term: str | None = None,
                only_albumartists: bool = False) -> dict[str, Artist]
```

Group tracks by artist.

**Arguments**:

- `tracks_term` - A track query. Artists are built from the matching
  tracks only.
- `only_albumartists` - Group by the album artist tag instead of the
  track artist. This keeps compilations and features from
  creating an artist entry for every guest.
  

**Returns**:

  Artists keyed by name, sorted by name. Tracks with a blank artist
  are left out.
  

**Raises**:

- `ValueError` - If the term is malformed.

<a id="mu.api.Api.get_playlists"></a>

#### get\_playlists

```python
def get_playlists(playlists_term: str | None = None) -> dict[int, Playlist]
```

Find playlists, along with their tracks in order.

**Arguments**:

- `playlists_term` - A playlist query such as `"title=Gym"` or
  `"id=3"`. Playlist queries search `id`, `title` and
  `description`, not track columns. Leave it out to get every
  playlist.
  

**Returns**:

  Matching playlists keyed by id, sorted by id.
  

**Raises**:

- `ValueError` - If the term is malformed.

<a id="mu.api.Api.favorite_tracks"></a>

#### favorite\_tracks

```python
def favorite_tracks(tracks_term: str) -> dict[int, Track]
```

Flip the favorite flag on matching tracks.

This toggles each track independently, so if the term matches a mix of
favorited and unfavorited tracks, each one ends up the opposite of how
it started.

**Arguments**:

- `tracks_term` - A track query, such as `"id=42"`.
  

**Returns**:

  The changed tracks, keyed by id, with their new favorite status.
  

**Raises**:

- `ValueError` - If the term is malformed.

<a id="mu.api.Api.increment_playcount_tracks"></a>

#### increment\_playcount\_tracks

```python
def increment_playcount_tracks(tracks_term: str,
                               amount: int) -> dict[int, Track]
```

Add to the play count of matching tracks.

**Arguments**:

- `tracks_term` - A track query, such as `"id=42"`.
- `amount` - How much to add. A negative number subtracts.
  

**Returns**:

  The changed tracks, keyed by id, with their new play counts.
  

**Raises**:

- `ValueError` - If the term is malformed.

<a id="mu.api.Api.remove_tracks"></a>

#### remove\_tracks

```python
def remove_tracks(tracks_term: str) -> dict[int, tuple[Track, bool]]
```

Remove matching tracks from the library.

The tracks are also taken out of every playlist, and those playlists
are renumbered so there are no gaps. The MP3 files stay on disk, so a
later `scan_source_folder` adds them back unless you delete the files
too.

**Arguments**:

- `tracks_term` - A track query, such as `"id=42"`.
  

**Returns**:

  A dict mapping each matched track's id to `(track, deleted)`, where
  `deleted` is True if the row was removed. Empty if nothing
  matched.
  

**Raises**:

- `ValueError` - If the term is malformed.

<a id="mu.api.Api.create_playlist"></a>

#### create\_playlist

```python
def create_playlist(title: str, description: str = "") -> Playlist
```

Create an empty playlist.

Playlist titles are unique. If a playlist with this title already
exists, it is returned unchanged and `description` is ignored, so it's
safe to call this repeatedly.

**Arguments**:

- `title` - The playlist's name.
- `description` - An optional description.
  

**Returns**:

  The new playlist, or the existing one with that title.

<a id="mu.api.Api.append_playlists"></a>

#### append\_playlists

```python
def append_playlists(playlists_term: str,
                     tracks_term: str) -> dict[int, Playlist]
```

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

**Arguments**:

- `playlists_term` - A playlist query, such as `"id=3"`.
- `tracks_term` - A track query for the tracks to add.
  

**Returns**:

  The matching playlists, keyed by id, with their updated tracks.
  

**Raises**:

- `ValueError` - If either term is malformed.

<a id="mu.api.Api.remove_from_playlist"></a>

#### remove\_from\_playlist

```python
def remove_from_playlist(playlists_term: str,
                         tracks_term: str) -> dict[int, Playlist]
```

Take tracks out of matching playlists.

The remaining tracks move up to close the gap. The tracks themselves
stay in your library.

**Arguments**:

- `playlists_term` - A playlist query, such as `"id=3"`.
- `tracks_term` - A track query for the tracks to remove.
  

**Returns**:

  The matching playlists, keyed by id, with their updated tracks.
  

**Raises**:

- `ValueError` - If either term is malformed.

<a id="mu.api.Api.insert_into_playlist"></a>

#### insert\_into\_playlist

```python
def insert_into_playlist(playlists_term: str, tracks_term: str,
                         position: int) -> dict[int, Playlist]
```

Insert tracks at a specific spot in matching playlists.

Existing tracks at and after `position` move down to make room. Tracks
already in a playlist are skipped.

**Arguments**:

- `playlists_term` - A playlist query, such as `"id=3"`.
- `tracks_term` - A track query for the tracks to insert.
- `position` - Where to insert, counting from 0. 0 puts the tracks at
  the top. Values past the end are treated as the end, and
  negative values as 0.
  

**Returns**:

  The matching playlists, keyed by id, with their updated tracks.
  

**Raises**:

- `ValueError` - If either term is malformed.

<a id="mu.api.Api.delete_playlists"></a>

#### delete\_playlists

```python
def delete_playlists(playlists_term: str) -> dict[int, tuple[Playlist, bool]]
```

Delete matching playlists.

Only the playlists are deleted. Their tracks stay in your library.

**Arguments**:

- `playlists_term` - A playlist query, such as `"id=3"`.
  

**Returns**:

  A dict mapping each matched playlist's id to `(playlist, deleted)`,
  where `playlist` is how it looked before deletion and `deleted`
  is True if it was removed.
  

**Raises**:

- `ValueError` - If the term is malformed.

