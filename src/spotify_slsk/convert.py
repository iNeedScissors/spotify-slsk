"""Exportify CSV -> JSON track list."""
import csv
import json
from pathlib import Path


def read_csvs(files):
    tracks, seen = [], set()
    for f in files:
        playlist = Path(f).stem
        with open(f, newline="", encoding="utf-8-sig") as fh:
            for row in csv.DictReader(fh):
                title = row.get("Track Name", "").strip()
                artists = [a.strip() for a in row.get("Artist Name(s)", row.get("Artist Name", "")).split(";")
                           if a.strip()]
                if not title or not artists:
                    continue
                key = (artists[0].lower(), title.lower())
                if key in seen:
                    continue
                seen.add(key)
                try:
                    dur = round(int(row.get("Duration (ms)", 0)) / 1000)
                except ValueError:
                    dur = 0
                tracks.append({"artist": artists[0], "artists": artists, "title": title,
                               "album": row.get("Album Name", "").strip(),
                               "duration_s": dur, "playlist": playlist})
    return tracks


def convert(out, files):
    tracks = read_csvs(files)
    Path(out).write_text(json.dumps(tracks, indent=2, ensure_ascii=False), encoding="utf-8")
    return len(tracks)
