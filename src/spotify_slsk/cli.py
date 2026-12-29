import argparse
import os
import sys
import urllib.error

from . import __version__
from .client import Client
from .convert import convert
from .ytmusic import SourceError
from .fetch import run


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):  # Windows consoles: avoid UnicodeEncodeError on artist names
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser(prog="spotify-slsk", description=__doc__)
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("convert", help="Exportify CSV files and/or YouTube Music playlists -> tracks.json")
    c.add_argument("out", help="JSON file to write")
    c.add_argument("sources", nargs="+", metavar="source",
                   help="Exportify CSV file, or a YouTube Music playlist URL / id (mix freely)")
    c.add_argument("--auth", help="YouTube Music headers file from `ytmusicapi browser`, for private playlists")

    f = sub.add_parser("fetch", help="search Soulseek for each track and queue downloads")
    f.add_argument("tracks")
    f.add_argument("--go", action="store_true", help="actually enqueue downloads (default is a dry run)")
    f.add_argument("--base", default=os.environ.get("NICOTINE_API_URL", "http://127.0.0.1:12339"))
    f.add_argument("--token", default=os.environ.get("NICOTINE_API_TOKEN", ""),
                   help="API token (or env NICOTINE_API_TOKEN)")
    f.add_argument("--wait", type=float, default=12, help="seconds to collect results per search")
    f.add_argument("--formats", default="flac,mp3", help="allowed extensions in preference order")
    f.add_argument("--min-bitrate", type=int, default=256, help="min kbps for lossy files")
    f.add_argument("--limit", type=int, default=0, help="only process the first N tracks")
    f.add_argument("--done", default=None, help="state file of queued tracks (default: in the app data dir)")
    f.add_argument("--library", action="append", help="folder to check for existing files; repeatable "
                                                      "(default: ~/Music)")
    f.add_argument("--no-library-check", action="store_true")
    f.add_argument("--retry-missing", action="store_true",
                   help="re-search tracks recorded as queued whose file is not on disk, skipping peers that failed")

    args = ap.parse_args(argv)
    if args.cmd == "convert":
        try:
            n = convert(args.out, args.sources, args.auth)
        except SourceError as e:
            print(e, file=sys.stderr)
            return 1
        print(f"{n} unique tracks -> {args.out}")
        return 0
    try:
        run(args, Client(args.base, args.token))
    except KeyboardInterrupt:
        print("\ninterrupted; re-run to continue where you left off")
        return 130
    except FileNotFoundError as e:
        print(f"File not found: {e.filename}", file=sys.stderr)
        return 1
    except urllib.error.HTTPError as e:
        if e.code == 401:
            print("The API rejected the token (401). Check --token / NICOTINE_API_TOKEN against the plugin's "
                  "api_token setting.", file=sys.stderr)
        else:
            print(f"API error: {e}", file=sys.stderr)
        return 1
    except (urllib.error.URLError, ConnectionError) as e:
        print(f"Cannot reach Nicotine+ API at {args.base}: {e}\n"
              "Is Nicotine+ running with the API plugin enabled, and is the token correct?", file=sys.stderr)
        return 1
    return 0
