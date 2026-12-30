"""Scoring of Soulseek results and detection of files already on disk."""
import json
import os
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

AUDIO = {".mp3", ".flac", ".m4a", ".ogg", ".opus", ".wav", ".aac", ".wma"}
_BRACKETS = re.compile(r"\(.*?\)|\[.*?\]")


@dataclass
class Prefs:
    formats: list = field(default_factory=lambda: ["flac", "mp3"])
    min_bitrate: int = 256


_INITIALISM = re.compile(r"\b(?:\w\.){2,}\w?")


def norm(s):
    """Lowercase words for matching: accents folded (Ÿ -> y, é -> e) and initialisms joined (B.I.G. -> big)."""
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()
    s = _INITIALISM.sub(lambda m: m.group(0).replace(".", ""), s)
    return re.sub(r"[^a-z0-9 ]", " ", s).split()


def title_words(title):
    return set(norm(_BRACKETS.sub("", title))) or set(norm(title))


ALT_WORDS = ("remix", "live", "karaoke", "cover", "extended", "instrumental", "acapella", "a cappella",
             "sped up", "slowed", "nightcore", "8d")


def is_alt_version(path, title):
    """True if the path marks an alternate version (remix, extended...) that the Spotify title does not."""
    return any(re.search(rf"\b{w}\b", path, re.I) and not re.search(rf"\b{w}\b", title, re.I) for w in ALT_WORDS)


def query_title(title):
    """Title for search queries: drop "(feat. X)" / "(with X)" parts, which often contain blocked artist names."""
    return re.sub(r"\s+", " ", _BRACKETS.sub(" ", title)).strip() or re.sub(r"[()\[\]]", " ", title).strip()


def score(item, t, prefs):
    """Return a score for a search result, or None if it is not acceptable."""
    if item.get("is_private"):  # locked share: the peer refuses with "File not shared" unless you are their buddy
        return None
    path = item["file_path"]
    ext = (item.get("extension") or path.rsplit(".", 1)[-1]).lower().lstrip(".")
    if ext not in prefs.formats:
        return None
    name = set(norm(path.replace("\\", " / ")))
    if not title_words(t["title"]) <= name:
        return None
    attrs = item.get("file_attributes") or {}
    bitrate = attrs.get("0")
    if ext == "mp3" and bitrate is not None and bitrate < prefs.min_bitrate:
        return None
    if not set(norm(t["artist"])) <= name:
        return None
    s = 30.0
    length = attrs.get("1")
    if t.get("duration_s") and length:
        diff = abs(length - t["duration_s"])
        if diff > 6:
            return None
        s += 20 - diff * 2
    s += (len(prefs.formats) - prefs.formats.index(ext)) * 10
    album_words = set(norm(t.get("album", "")))
    if album_words and album_words <= name:
        s += 25
    if re.search(r"(^|[\\/ _-])(va|various|various artists|bravo|now that|compilation|hits)[ _-]", path, re.I):
        s -= 30
    if item.get("free_upload_slots"):
        s += 15
    s -= min(item.get("queue_position") or 0, 50) * 0.3
    s += min((item.get("upload_speed") or 0) / 1_000_000, 5)
    if is_alt_version(path, t["title"]):
        s -= 25
    return s


def describe(item):
    """Short format summary of a result, e.g. "MP3 320k 3:58"."""
    a = item.get("file_attributes") or {}
    parts = [(item.get("extension") or item["file_path"].rsplit(".", 1)[-1]).lower().lstrip(".").upper()]
    if a.get("0"):
        parts.append(f"{a['0']}k")
    if a.get("1"):
        parts.append(f"{a['1'] // 60}:{a['1'] % 60:02d}")
    return " ".join(parts)


def best_match(items, t, prefs, exclude_users=()):
    scored = [(score(it, t, prefs), idx, it) for idx, it in enumerate(items)
              if it.get("username") not in exclude_users]
    scored = [x for x in scored if x[0] is not None]
    return max(scored, key=lambda x: x[0], default=None)


class Library:
    """Index of local audio files (path words + tags), with an on-disk tag cache."""

    def __init__(self, roots, cache_file):
        import mutagen  # imported lazily so scoring tests don't need it

        cache_file = Path(cache_file)
        try:
            cache = json.loads(cache_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cache = {}
        self.entries = []
        for root in roots:
            for dp, _dn, fns in os.walk(root):
                for fn in fns:
                    if os.path.splitext(fn)[1].lower() not in AUDIO:
                        continue
                    full = os.path.join(dp, fn)
                    try:
                        mtime = os.path.getmtime(full)
                    except OSError:
                        continue
                    ent = cache.get(full)
                    if not ent or ent["m"] != mtime:
                        tagtext = ""
                        try:
                            mf = mutagen.File(full, easy=True)
                            if mf:
                                tagtext = " ".join(" ".join(mf.get(k, []))
                                                   for k in ("artist", "albumartist", "title"))
                        except Exception:  # unreadable file: path words only
                            pass
                        ent = cache[full] = {"m": mtime, "t": tagtext}
                    self.entries.append((set(norm(full)) | set(norm(ent["t"])), full))
        cache_file.write_text(json.dumps(cache), encoding="utf-8")

    def __len__(self):
        return len(self.entries)

    def find(self, t):
        tw, aw = title_words(t["title"]), set(norm(t["artist"]))
        for words, p in self.entries:
            if tw <= words and aw <= words and not is_alt_version(p, t["title"]):
                return p
        return None
