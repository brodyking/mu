#  _   _
# | | | | mu
# | |_| | (c) 2026 all rights reserved
# | ._,_| https://github.com/brodyking/mu
# |_|

"""
Plain data classes for the things in your library.

The `mu.api.Api` methods return these classes. They are snapshots: changing an
attribute does not write anything back to the database. Use the `mu.api.Api`
methods for that. Every class has a `get_dict()` method that returns
JSON-friendly data, which is what `muweb` sends to the browser.
"""


class Track:
    """
    One song in your library.

    The tag fields (`title`, `artist`, `album`, `albumartist`, `genre`,
    `date`, `tracknumber` and `discnumber`) come from the MP3's ID3 tags and
    are `None` when the file doesn't have that tag. Every attribute name is
    also a column you can use in a track query.
    """

    id: int
    """The track's id in the database. Stable for as long as the track is in
    the library."""
    favorite: bool
    """Whether you've favorited the track."""
    title: str
    """The song title."""
    artist: str
    """The track artist, which can include featured artists."""
    album: str
    """The album title."""
    plays: int
    """How many times the track has been played."""
    time: str
    """The duration as text, such as `"3:42"` or `"1:02:09"`. Use
    `get_time_ms` for a number."""
    dateadded: str
    """When the track was added. Only set for tracks imported from iTunes,
    and `None` otherwise."""
    tracknumber: int
    """The track's position on its disc."""
    albumartist: str
    """The album artist, which groups tracks into albums."""
    discnumber: int
    """The disc number, for multi-disc albums."""
    genre: str
    """The genre tag."""
    date: str
    """The release date tag, usually just a year."""
    filepath: str
    """The absolute path to the MP3 file."""
    filename: str
    """The file's name, without its folder."""
    albumart: str
    """The cover art's file name inside the library's album art folder, or
    `None` if the file has no embedded art."""

    def __init__(self, response: dict):
        """
        Build a track from a database row.

        You normally get tracks from `mu.api.Api` instead of making them.

        Args:
            response: A row from the `tracks` table, or any mapping with the
                same keys.
        """
        self.id = response["id"]
        self.favorite = bool(response["favorite"])
        self.title = response["title"]
        self.artist = response["artist"]
        self.album = response["album"]
        self.plays = response["plays"]
        self.time = response["time"]
        self.dateadded = response["dateadded"]
        self.tracknumber = response["tracknumber"]
        self.albumartist = response["albumartist"]
        self.discnumber = response["discnumber"]
        self.genre = response["genre"]
        self.date = response["date"]
        self.filepath = response["filepath"]
        self.filename = response["filename"]
        self.albumart = response["albumart"]

    def get_time_ms(self) -> int:
        """
        Return the track's duration in milliseconds.

        Returns:
            The duration parsed from `time`, such as 222000 for `"3:42"`.
        """
        seconds: int = 0
        for part in self.time.split(":"):
            seconds = seconds * 60 + int(part)
        return seconds * 1000

    def get_dict(self) -> dict:
        """
        Return the track as a plain dict, ready for `json.dumps`.

        Returns:
            Every attribute of the track, keyed by attribute name.
        """
        return {
            "id": self.id,
            "favorite": self.favorite,
            "title": self.title,
            "artist": self.artist,
            "album": self.album,
            "plays": self.plays,
            "time": self.time,
            "dateadded": self.dateadded,
            "tracknumber": self.tracknumber,
            "albumartist": self.albumartist,
            "discnumber": self.discnumber,
            "genre": self.genre,
            "date": self.date,
            "filepath": self.filepath,
            "filename": self.filename,
            "albumart": self.albumart,
        }


class Album:
    """
    The tracks that share an album title and album artist.

    Albums aren't stored in the database. `mu.api.Api.get_albums` builds them
    by grouping tracks.
    """

    title: str
    """The album title."""
    albumartist: str
    """The album artist."""
    tracks: list[Track]
    """The album's tracks, in disc and track number order."""

    def __init__(self, title: str, albumartist: str, tracks: list[Track]):
        """
        Group tracks into an album.

        Args:
            title: The album title.
            albumartist: The album artist.
            tracks: The album's tracks, in the order to keep them.
        """
        self.title = title
        self.albumartist = albumartist
        self.tracks = tracks

    def get_dict(self) -> dict:
        """
        Return the album as a plain dict, ready for `json.dumps`.

        Returns:
            The title, the album artist, and each track as a dict.
        """
        return {
            "title": self.title,
            "albumartist": self.albumartist,
            "tracks": [t.get_dict() for t in self.tracks],
        }


class Playlist:
    """
    A named, ordered list of tracks.

    To change a playlist, use the playlist methods on `mu.api.Api`, such as
    `mu.api.Api.append_playlists`. Editing `tracks` here doesn't save
    anything.
    """

    id: int
    """The playlist's id in the database."""
    title: str
    """The playlist's name. Titles are unique."""
    description: str
    """The playlist's description. An empty string if it has none."""
    tracks: list[Track]
    """The playlist's tracks, in playlist order."""

    def __init__(
        self,
        id: int,
        title: str,
        description: str = "",
        tracks: list[Track] | None = None,
    ):
        """
        Build a playlist.

        You normally get playlists from `mu.api.Api` instead of making them.

        Args:
            id: The playlist's database id.
            title: The playlist's name.
            description: The description. `None` is stored as an empty
                string.
            tracks: The playlist's tracks, in order. Defaults to no tracks.
        """
        self.id = id
        self.title = title
        self.description = description if description is not None else ""
        self.tracks = tracks if tracks else []

    def get_dict(self) -> dict:
        """
        Return the playlist as a plain dict, ready for `json.dumps`.

        Returns:
            The id, title, description, and each track as a dict.
        """
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "tracks": [t.get_dict() for t in self.tracks],
        }


class Artist:
    """
    An artist and their tracks.

    Like albums, artists aren't stored in the database.
    `mu.api.Api.get_artists` builds them by grouping tracks by the artist or
    album artist tag.
    """

    name: str
    """The artist's name, exactly as it appears in the tags."""
    tracks: list[Track]
    """The artist's tracks, sorted by album, then disc and track number."""

    def __init__(self, name: str, tracks: list[Track]) -> None:
        """
        Group tracks under an artist.

        Args:
            name: The artist's name.
            tracks: Their tracks, in the order to keep them.
        """
        self.name = name
        self.tracks = tracks

    def get_dict(self) -> dict:
        """
        Return the artist as a plain dict, ready for `json.dumps`.

        Returns:
            The name and each track as a dict.
        """
        return {"name": self.name, "tracks": [t.get_dict() for t in self.tracks]}
