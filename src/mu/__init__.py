#  _   _
# | | | | mu
# | |_| | (c) 2026 all rights reserved
# | ._,_| https://github.com/brodyking/mu
# |_|

"""
**µ** (mu) is a personal music library for your MP3 collection. It keeps your
files in one folder, stores their tags, play counts, favorites and playlists in
a SQLite database, and gives you three ways in: the `mu` command line tool, the
`mutui` terminal player, and the `muweb` browser player. All three are built on
the Python API documented here, so anything they can do, your own scripts can do
too.

## Quick start

Everything goes through a single `mu.api.Api` object. Creating one opens (or
creates) your library, and every method on it reads from or writes to that
library.

```python
from mu.api import Api

api = Api()

# Copy a folder of MP3s into the library.
for result in api.import_media("/path/to/new-album"):
    status = "ok" if result["ok"] else result["error"]
    print(f"[{result['count']}/{result['total']}] {result['filename']}: {status}")

# Your ten most played tracks.
top = api.get_tracks(order_by="plays", descending=True)
for track in list(top.values())[:10]:
    print(f"{track.title} by {track.artist} ({track.plays} plays)")

# A playlist of everything by one artist.
gym = api.create_playlist("Gym", description="Loud things")
api.append_playlists(f"id={gym.id}", "artist=Kanye West")
```

## Where your library lives

By default µ keeps everything under `~/Music/mu/`:

```
~/Music/mu/
├── mu.db       the SQLite database: tracks, playlists, play counts
├── source/     your MP3 files, sorted into Artist/Album/ folders
└── albumart/   cover art pulled out of the files, one copy per image
```

You can point `mu.api.Api` at other locations by passing `db_path`,
`source_path` and `albumart_path`, which is handy for tests or for keeping more
than one library. Backing up the `mu` folder backs up the whole library. File
paths are stored as absolute paths, so moving the folder means the paths in the
database need updating.

## Finding things: query syntax

Most methods take a *term*, a short string that picks out the tracks or
playlists to work on. A term is made of filters, and each filter compares one
column against a value:

| Term | Matches |
| ---- | ------- |
| `artist=Pink Floyd` | tracks whose artist is exactly *Pink Floyd* (case sensitive) |
| `artist:pink` | tracks whose artist contains *pink*, ignoring case |
| `artist=Pink Floyd&album:moon` | both conditions must hold (AND) |
| `artist=Pink Floyd,artist=David Gilmour` | either side may match (OR) |
| `title="Sex & Candy"` | quotes let a value contain `&` or `,` |
| `favorite=1` | your favorited tracks |

`&` binds tighter than `,`, so `a=1&b=2,c=3` means *(a and b) or c*. Track
terms can use any column of `mu.models.Track` (`id`, `title`, `artist`,
`album`, `albumartist`, `genre`, `date`, `plays`, `favorite` and so on).
Playlist terms can use `id`, `title` and `description`. The full lists are in
`mu.database.Database.SEARCHABLE`.

A malformed term raises `ValueError` with a short explanation, such as a missing
`=` or `:`, an empty value, or an unknown column. If a term comes from user
input, catch it:

```python
try:
    tracks = api.get_tracks(user_input)
except ValueError as error:
    print(f"Bad query: {error}")
```

Albums and artists don't have terms of their own: `mu.api.Api.get_albums` and
`mu.api.Api.get_artists` filter the underlying tracks and group whatever
matches.

## What you get back

Reads return dictionaries keyed by id, so you can look things up directly or
loop over `.values()`. Tracks, albums, artists and playlists come back as the
plain classes in `mu.models`, and each one has a `get_dict()` method that turns
it into JSON-friendly data.

Methods that change the library return the updated objects, so a client can
refresh its display without a second query. Long-running jobs, like importing
and scanning, are generators that yield one progress record per file. They
do nothing until you iterate over them.

## Modules

- [`mu.api`](mu.api.md) is the public interface. Start here.
- [`mu.models`](mu.models.md) holds the `Track`, `Album`, `Artist` and `Playlist` classes.
- [`mu.itunesimport`](mu.itunesimport.md) imports an iTunes or Apple Music library export.
- [`mu.database`](mu.database.md) is the SQLite layer underneath `mu.api.Api`.
- [`mu.file`](mu.file.md) reads MP3 tags and copies files into the library.
- `mu.main` and `mu.io` make up the `mu` command line tool.
"""
