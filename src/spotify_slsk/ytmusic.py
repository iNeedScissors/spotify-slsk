"""Read YouTube Music playlists into our track format (via the unofficial ytmusicapi library)."""
import re
from urllib.parse import parse_qs, urlparse

_BARE_ID = re.compile(r"^[A-Za-z0-9_-]{10,}$")
# Videos (not album audio): the title is usually "Artist - Song (Official Video)" and the length differs from
# the studio track, so we clean the title and skip the duration check for them.
_VIDEO_TYPES = {"MUSIC_VIDEO_TYPE_OMV", "MUSIC_VIDEO_TYPE_UGC"}
_NOISE = re.compile(
    r"\s*[\(\[]\s*(official\s*)?(music\s*)?(video|audio|lyrics?(\s*video)?|visuali[sz]er|hd|hq|4k)\s*[\)\]]", re.I)


class SourceError(Exception):
    """A playlist could not be read; the message is meant for the user."""


def playlist_id(arg):
    """Playlist id from a YouTube / YouTube Music URL or a bare id (PL..., OLAK5uy_..., LM); else None."""
    if arg.startswith(("http://", "https://")):
        return parse_qs(urlparse(arg).query).get("list", [None])[0]
    if arg == "LM" or _BARE_ID.match(arg):
        return arg
    return None


def clean_video_title(title, artist):
    title = _NOISE.sub("", title).strip()
    stripped = re.sub(rf"^\s*{re.escape(artist)}\s*[-\u2013\u2014:]\s*", "", title, flags=re.I).strip()
    return stripped or title


def to_track(item, playlist):
    """Convert one ytmusicapi playlist entry to a track dict, or None if it has no usable metadata."""
    title = (item.get("title") or "").strip()
    artists = [re.sub(r"\s*-\s*Topic$", "", a["name"].strip())
               for a in item.get("artists") or [] if a and a.get("name")]
    if not title or not artists:
        return None
    duration = item.get("duration_seconds") or 0
    if item.get("videoType") in _VIDEO_TYPES:
        title = clean_video_title(title, artists[0])
        duration = 0
    return {"artist": artists[0], "artists": artists, "title": title,
            "album": ((item.get("album") or {}).get("name") or "").strip(),
            "duration_s": int(duration), "playlist": playlist}


def read_playlist(source, auth=None):
    """Return (playlist_title, [track dicts], skipped_count) for a YouTube Music playlist URL or id."""
    pid = playlist_id(source)
    if not pid:
        raise SourceError(f"{source!r} is not a file, a YouTube Music playlist URL or a playlist id")
    try:
        from ytmusicapi import YTMusic
        data = (YTMusic(auth) if auth else YTMusic()).get_playlist(pid, limit=None)
    except ImportError as e:
        raise SourceError("YouTube Music support needs the 'ytmusicapi' package (pip install ytmusicapi)") from e
    except Exception as e:  # ytmusicapi raises assorted network / parsing / auth errors
        raise SourceError(
            f"Could not read playlist {pid} ({type(e).__name__}); it may not exist.\n"
            "If it is private, set it to Unlisted/Public in YouTube Music (playlist menu -> Edit -> "
            "Privacy), or pass --auth with a headers file made by `ytmusicapi browser`.") from e
    title = data.get("title") or pid
    tracks = [to_track(item, title) for item in data.get("tracks", [])]
    return title, [t for t in tracks if t], sum(1 for t in tracks if t is None)
