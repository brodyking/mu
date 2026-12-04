# Contents

* [mu.itunesimport](#mu.itunesimport)
  * [ITunesImport](#mu.itunesimport.ITunesImport)
    * [\_\_init\_\_](#mu.itunesimport.ITunesImport.__init__)
    * [parse\_plist\_dict](#mu.itunesimport.ITunesImport.parse_plist_dict)
    * [parse\_plist\_value](#mu.itunesimport.ITunesImport.parse_plist_value)
    * [plist\_url\_to\_path](#mu.itunesimport.ITunesImport.plist_url_to_path)
    * [import\_tracks](#mu.itunesimport.ITunesImport.import_tracks)
    * [import\_playlists](#mu.itunesimport.ITunesImport.import_playlists)
    * [run](#mu.itunesimport.ITunesImport.run)

<a id="mu.itunesimport"></a>

# mu.itunesimport

Import an iTunes or Apple Music library into µ.

In iTunes, or in Music on macOS, choose *File > Library > Export Library…* to
save a `Library.xml` file, then hand it to `ITunesImport`. The `mu itunes`
command does the same thing from the terminal.

<a id="mu.itunesimport.ITunesImport"></a>

## ITunesImport

```python
class ITunesImport()
```

Imports tracks and playlists from an iTunes or Music `Library.xml`.

Each MP3 in the export is copied into your library, along with its play
count, date added and loved status. Then your playlists are recreated in
the same order. Tracks that aren't MP3s, aren't on this computer, or
can't be found are skipped, and any playlist entries for them are dropped.
System playlists like *Music* and *Downloaded* aren't imported.

Run an import once per library. Running it again copies the files again
and adds them as new tracks.

For example:

```python
from mu.api import Api
from mu.itunesimport import ITunesImport

importer = ITunesImport(Api(), "/Users/me/Desktop/Library.xml")
for record in importer.run():
    if not record["ok"]:
        print(f"{record['name']}: {record['error']}")
```

<a id="mu.itunesimport.ITunesImport.__init__"></a>

#### \_\_init\_\_

```python
def __init__(api: Api, filepath: Path | str) -> None
```

Read an exported library file.

The whole file is parsed here, but nothing is imported until you
iterate over `run`.

**Arguments**:

- `api` - The library to import into.
- `filepath` - The exported `Library.xml`.
  

**Raises**:

- `FileNotFoundError` - If the file doesn't exist.
- `xml.etree.ElementTree.ParseError` - If the file isn't valid XML.

<a id="mu.itunesimport.ITunesImport.parse_plist_dict"></a>

#### parse\_plist\_dict

```python
@staticmethod
def parse_plist_dict(dict_element) -> dict
```

Parse a plist <dict> element (alternating key/value children).

<a id="mu.itunesimport.ITunesImport.parse_plist_value"></a>

#### parse\_plist\_value

```python
@staticmethod
def parse_plist_value(elem)
```

Parse a plist value element into the matching Python type.

<a id="mu.itunesimport.ITunesImport.plist_url_to_path"></a>

#### plist\_url\_to\_path

```python
@staticmethod
def plist_url_to_path(url: str) -> Path | None
```

A file:// Location -> local Path. Non-file (remote) tracks -> None.

<a id="mu.itunesimport.ITunesImport.import_tracks"></a>

#### import\_tracks

```python
def import_tracks(batch_size: int = 100) -> Iterator[dict]
```

Import the library's tracks.

Call `run` instead unless you only want tracks. Playlists can only be
imported after the tracks in them.

**Arguments**:

- `batch_size` - How many tracks to commit per database transaction.
  

**Yields**:

  One progress record per track. See `run` for the keys.

<a id="mu.itunesimport.ITunesImport.import_playlists"></a>

#### import\_playlists

```python
def import_playlists() -> Iterator[dict]
```

Recreate the library's playlists, keeping their track order.

Only tracks that were imported by `import_tracks` during this run end
up in the playlists.

**Yields**:

  One progress record per playlist. See `run` for the keys.

<a id="mu.itunesimport.ITunesImport.run"></a>

#### run

```python
def run(batch_size: int = 100) -> Iterator[dict]
```

Import everything: tracks first, then playlists.

Nothing happens until you iterate over the result.

**Arguments**:

- `batch_size` - How many tracks to commit per database transaction.
  

**Yields**:

  One progress record per track and then per playlist, with these
  keys:
  
  - `kind` (str): `"track"` or `"playlist"`.
  - `ok` (bool): False if this item failed.
  - `count` (int): this item's position, starting at 1.
  - `total` (int): the number of tracks or playlists.
  - `name` (str): the item's name in iTunes.
  - `error` (str | None): what went wrong, if `ok` is False.
  - `track` (mu.models.Track | None): the imported track.
  - `playlist` (mu.models.Playlist | None): the imported
  playlist.

