"""Playlist sources (Exportify CSV files, YouTube Music playlists) -> one deduplicated JSON track list."""
import csv
import json
import os
from pathlib import Path

from .ytmusic import SourceError, read_playlist


def read_csv(path):
    playlist = Path(path).stem
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            title = row.get("Track Name", "").strip()
            artists = [a.strip() for a in row.get("Artist Name(s)", row.get("Artist Name", "")).split(";")
                       if a.strip()]
            if not title or not artists:
                continue
            raw = row.get("Track Duration (ms)") or row.get("Duration (ms)") or 0  # name varies by Exportify version
            try:
                dur = round(int(raw) / 1000)
            except ValueError:
                dur = 0
            yield {"artist": artists[0], "artists": artists, "title": title,
                   "album": row.get("Album Name", "").strip(), "duration_s": dur, "playlist": playlist}


def read_sources(sources, auth=None, log=print):
    """Read CSV files and YouTube Music playlists (URL or id); duplicates across all sources are dropped."""
    tracks, seen = [], set()
    for src in sources:
        if os.path.exists(src):
            found, skipped = list(read_csv(src)), 0
            name = Path(src).name
        else:
            name, found, skipped = read_playlist(src, auth)
        added = 0
        for t in found:
            key = (t["artist"].lower(), t["title"].lower())
            if key not in seen:
                seen.add(key)
                tracks.append(t)
                added += 1
        extra = f", {skipped} without metadata skipped" if skipped else ""
        log(f"{name}: {len(found)} tracks, {added} new{extra}")
    return tracks


def convert(out, sources, auth=None, log=print):
    tracks = read_sources(sources, auth, log)
    Path(out).write_text(json.dumps(tracks, indent=2, ensure_ascii=False), encoding="utf-8")
    return len(tracks)
