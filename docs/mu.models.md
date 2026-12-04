# Contents

* [mu.models](#mu.models)
  * [Track](#mu.models.Track)
    * [id](#mu.models.Track.id)
    * [favorite](#mu.models.Track.favorite)
    * [title](#mu.models.Track.title)
    * [artist](#mu.models.Track.artist)
    * [album](#mu.models.Track.album)
    * [plays](#mu.models.Track.plays)
    * [time](#mu.models.Track.time)
    * [dateadded](#mu.models.Track.dateadded)
    * [tracknumber](#mu.models.Track.tracknumber)
    * [albumartist](#mu.models.Track.albumartist)
    * [discnumber](#mu.models.Track.discnumber)
    * [genre](#mu.models.Track.genre)
    * [date](#mu.models.Track.date)
    * [filepath](#mu.models.Track.filepath)
    * [filename](#mu.models.Track.filename)
    * [albumart](#mu.models.Track.albumart)
    * [\_\_init\_\_](#mu.models.Track.__init__)
    * [get\_time\_ms](#mu.models.Track.get_time_ms)
    * [get\_dict](#mu.models.Track.get_dict)
  * [Album](#mu.models.Album)
    * [title](#mu.models.Album.title)
    * [albumartist](#mu.models.Album.albumartist)
    * [tracks](#mu.models.Album.tracks)
    * [\_\_init\_\_](#mu.models.Album.__init__)
    * [get\_dict](#mu.models.Album.get_dict)
  * [Playlist](#mu.models.Playlist)
    * [id](#mu.models.Playlist.id)
    * [title](#mu.models.Playlist.title)
    * [description](#mu.models.Playlist.description)
    * [tracks](#mu.models.Playlist.tracks)
    * [\_\_init\_\_](#mu.models.Playlist.__init__)
    * [get\_dict](#mu.models.Playlist.get_dict)
  * [Artist](#mu.models.Artist)
    * [name](#mu.models.Artist.name)
    * [tracks](#mu.models.Artist.tracks)
    * [\_\_init\_\_](#mu.models.Artist.__init__)
    * [get\_dict](#mu.models.Artist.get_dict)

<a id="mu.models"></a>

# mu.models

Plain data classes for the things in your library.

The `mu.api.Api` methods return these classes. They are snapshots: changing an
attribute does not write anything back to the database. Use the `mu.api.Api`
methods for that. Every class has a `get_dict()` method that returns
JSON-friendly data, which is what `muweb` sends to the browser.

<a id="mu.models.Track"></a>

## Track

```python
class Track()
```

One song in your library.

The tag fields (`title`, `artist`, `album`, `albumartist`, `genre`,
`date`, `tracknumber` and `discnumber`) come from the MP3's ID3 tags and
are `None` when the file doesn't have that tag. Every attribute name is
also a column you can use in a track query.

<a id="mu.models.Track.id"></a>

#### id

The track's id in the database. Stable for as long as the track is in
the library.

<a id="mu.models.Track.favorite"></a>

#### favorite

Whether you've favorited the track.

<a id="mu.models.Track.title"></a>

#### title

The song title.

<a id="mu.models.Track.artist"></a>

#### artist

The track artist, which can include featured artists.

<a id="mu.models.Track.album"></a>

#### album

The album title.

<a id="mu.models.Track.plays"></a>

#### plays

How many times the track has been played.

<a id="mu.models.Track.time"></a>

#### time

The duration as text, such as `"3:42"` or `"1:02:09"`. Use
`get_time_ms` for a number.

<a id="mu.models.Track.dateadded"></a>

#### dateadded

When the track was added. Only set for tracks imported from iTunes,
and `None` otherwise.

<a id="mu.models.Track.tracknumber"></a>

#### tracknumber

The track's position on its disc.

<a id="mu.models.Track.albumartist"></a>

#### albumartist

The album artist, which groups tracks into albums.

<a id="mu.models.Track.discnumber"></a>

#### discnumber

The disc number, for multi-disc albums.

<a id="mu.models.Track.genre"></a>

#### genre

The genre tag.

<a id="mu.models.Track.date"></a>

#### date

The release date tag, usually just a year.

<a id="mu.models.Track.filepath"></a>

#### filepath

The absolute path to the MP3 file.

<a id="mu.models.Track.filename"></a>

#### filename

The file's name, without its folder.

<a id="mu.models.Track.albumart"></a>

#### albumart

The cover art's file name inside the library's album art folder, or
`None` if the file has no embedded art.

<a id="mu.models.Track.__init__"></a>

#### \_\_init\_\_

```python
def __init__(response: dict)
```

Build a track from a database row.

You normally get tracks from `mu.api.Api` instead of making them.

**Arguments**:

- `response` - A row from the `tracks` table, or any mapping with the
  same keys.

<a id="mu.models.Track.get_time_ms"></a>

#### get\_time\_ms

```python
def get_time_ms() -> int
```

Return the track's duration in milliseconds.

**Returns**:

  The duration parsed from `time`, such as 222000 for `"3:42"`.

<a id="mu.models.Track.get_dict"></a>

#### get\_dict

```python
def get_dict() -> dict
```

Return the track as a plain dict, ready for `json.dumps`.

**Returns**:

  Every attribute of the track, keyed by attribute name.

<a id="mu.models.Album"></a>

## Album

```python
class Album()
```

The tracks that share an album title and album artist.

Albums aren't stored in the database. `mu.api.Api.get_albums` builds them
by grouping tracks.

<a id="mu.models.Album.title"></a>

#### title

The album title.

<a id="mu.models.Album.albumartist"></a>

#### albumartist

The album artist.

<a id="mu.models.Album.tracks"></a>

#### tracks

The album's tracks, in disc and track number order.

<a id="mu.models.Album.__init__"></a>

#### \_\_init\_\_

```python
def __init__(title: str, albumartist: str, tracks: list[Track])
```

Group tracks into an album.

**Arguments**:

- `title` - The album title.
- `albumartist` - The album artist.
- `tracks` - The album's tracks, in the order to keep them.

<a id="mu.models.Album.get_dict"></a>

#### get\_dict

```python
def get_dict() -> dict
```

Return the album as a plain dict, ready for `json.dumps`.

**Returns**:

  The title, the album artist, and each track as a dict.

<a id="mu.models.Playlist"></a>

## Playlist

```python
class Playlist()
```

A named, ordered list of tracks.

To change a playlist, use the playlist methods on `mu.api.Api`, such as
`mu.api.Api.append_playlists`. Editing `tracks` here doesn't save
anything.

<a id="mu.models.Playlist.id"></a>

#### id

The playlist's id in the database.

<a id="mu.models.Playlist.title"></a>

#### title

The playlist's name. Titles are unique.

<a id="mu.models.Playlist.description"></a>

#### description

The playlist's description. An empty string if it has none.

<a id="mu.models.Playlist.tracks"></a>

#### tracks

The playlist's tracks, in playlist order.

<a id="mu.models.Playlist.__init__"></a>

#### \_\_init\_\_

```python
def __init__(id: int,
             title: str,
             description: str = "",
             tracks: list[Track] | None = None)
```

Build a playlist.

You normally get playlists from `mu.api.Api` instead of making them.

**Arguments**:

- `id` - The playlist's database id.
- `title` - The playlist's name.
- `description` - The description. `None` is stored as an empty
  string.
- `tracks` - The playlist's tracks, in order. Defaults to no tracks.

<a id="mu.models.Playlist.get_dict"></a>

#### get\_dict

```python
def get_dict() -> dict
```

Return the playlist as a plain dict, ready for `json.dumps`.

**Returns**:

  The id, title, description, and each track as a dict.

<a id="mu.models.Artist"></a>

## Artist

```python
class Artist()
```

An artist and their tracks.

Like albums, artists aren't stored in the database.
`mu.api.Api.get_artists` builds them by grouping tracks by the artist or
album artist tag.

<a id="mu.models.Artist.name"></a>

#### name

The artist's name, exactly as it appears in the tags.

<a id="mu.models.Artist.tracks"></a>

#### tracks

The artist's tracks, sorted by album, then disc and track number.

<a id="mu.models.Artist.__init__"></a>

#### \_\_init\_\_

```python
def __init__(name: str, tracks: list[Track]) -> None
```

Group tracks under an artist.

**Arguments**:

- `name` - The artist's name.
- `tracks` - Their tracks, in the order to keep them.

<a id="mu.models.Artist.get_dict"></a>

#### get\_dict

```python
def get_dict() -> dict
```

Return the artist as a plain dict, ready for `json.dumps`.

**Returns**:

  The name and each track as a dict.

