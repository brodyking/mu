# Contents

* [mu.file](#mu.file)
  * [read\_metadata](#mu.file.read_metadata)
  * [extract\_album\_art](#mu.file.extract_album_art)
  * [format\_duration](#mu.file.format_duration)
  * [copy\_file\_to\_source](#mu.file.copy_file_to_source)

<a id="mu.file"></a>

# mu.file

Reading MP3 files and copying them into the library.

These functions work on files only and never touch the database.
`mu.api.Api` calls them during imports and scans. They are public in case you
want to read tags without adding a file to your library.

<a id="mu.file.read_metadata"></a>

#### read\_metadata

```python
def read_metadata(file_path: Path, albumart_path: Path | None) -> dict
```

Read an MP3's tags, duration and cover art.

**Arguments**:

- `file_path` - The MP3 to read.
- `albumart_path` - Where to save embedded cover art. Each image is saved
  once, named after a hash of its contents, so albums that share art
  share a file. Pass `None` to skip the art.
  

**Returns**:

  A dict with the keys `title`, `artist`, `album`, `albumartist`,
  `date`, `genre`, `time`, `tracknumber`, `discnumber`, `filepath`,
  `filename` and `albumart`. Missing tags are `None`. `albumart` is
  the saved image's file name, not a full path.
  

**Raises**:

- `ValueError` - If the file isn't a readable MP3.

<a id="mu.file.extract_album_art"></a>

#### extract\_album\_art

```python
def extract_album_art(tags, albumart_path: Path) -> str | None
```

Save an MP3's embedded cover art.

If a file embeds several images, the front cover is preferred. The image
is saved as `<sha256>.<ext>`, and isn't written again if that file already
exists.

**Arguments**:

- `tags` - The file's ID3 tags, from `mutagen`. May be `None`.
- `albumart_path` - The folder to save the image in.
  

**Returns**:

  The saved image's file name, or `None` if there was no art.

<a id="mu.file.format_duration"></a>

#### format\_duration

```python
def format_duration(seconds: int | None) -> str
```

Format a duration for display.

**Arguments**:

- `seconds` - The duration in seconds. `None` counts as 0.
  

**Returns**:

  `"m:ss"`, or `"h:mm:ss"` for an hour or more. For example, 222
  becomes `"3:42"`.

<a id="mu.file.copy_file_to_source"></a>

#### copy\_file\_to\_source

```python
def copy_file_to_source(src: Path,
                        source_path: Path,
                        albumart_path: Path,
                        meta: dict | None = None) -> dict
```

Copy an MP3 into the library's source folder.

The copy goes in `source_path/Artist/Album/`, using "Unknown Artist" or
"Unknown Album" for missing tags and replacing characters that aren't
allowed in folder names. An existing file is never overwritten: a second
`song.mp3` becomes `song (1).mp3`. This only copies the file. It doesn't
add it to the database.

**Arguments**:

- `src` - The MP3 to copy.
- `source_path` - The library's source folder.
- `albumart_path` - Where to save cover art, if the file has to be read.
- `meta` - The result of `read_metadata` for `src`, if you already have it,
  so the file isn't read twice. It is not modified.
  

**Returns**:

  The file's metadata, with `filepath` and `filename` pointing at the
  copy.
  

**Raises**:

- `ValueError` - If the file isn't a readable MP3.

