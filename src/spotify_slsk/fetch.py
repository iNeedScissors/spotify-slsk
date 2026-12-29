"""Search Soulseek (via Nicotine+) for each track and queue the best match."""
import json
import time
from pathlib import Path

from .matching import Library, Prefs, best_match, describe, query_title
from .paths import data_dir, default_library


def run(args, client):
    tracks = json.loads(Path(args.tracks).read_text(encoding="utf-8"))
    done_file = Path(args.done) if args.done else data_dir() / "done.json"
    try:
        done = json.loads(done_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        done = {}
    if args.limit:
        tracks = tracks[:args.limit]
    prefs = Prefs(formats=[f.strip().lower() for f in args.formats.split(",")], min_bitrate=args.min_bitrate)

    library = None
    if not args.no_library_check:
        roots = args.library or [default_library()]
        library = Library(roots, data_dir() / "library_cache.json")
        print(f"indexed {len(library)} local audio files")

    # Tracks recorded as queued whose file never arrived: search again, skipping the peers that failed.
    avoid = {}
    if args.retry_missing:
        if library is None:
            raise SystemExit("--retry-missing needs the library check (drop --no-library-check)")
        for t in tracks:
            key = f'{t["artist"]} - {t["title"]}'
            if key in done and not library.find(t):
                avoid[key] = set(done[key].get("tried") or [done[key]["user"]])
        print(f"retrying {len(avoid)} queued track(s) that are not on disk, avoiding the peers that failed")

    client.call("GET", "/status")  # fail early if the plugin is unreachable / token wrong
    if not args.go:
        print("(dry run: nothing will be queued; pass --go to download)")

    for i, t in enumerate(tracks, 1):
        key = f'{t["artist"]} - {t["title"]}'
        if key in done and key not in avoid:
            continue
        print(f"[{i}/{len(tracks)}] {key}")
        local = library.find(t) if library else None
        if local:
            print(f"   already have: {local}")
            continue
        clean_title = query_title(t["title"])
        # Some artist names return nothing: fall back to title-only / title+album (artist still required in path).
        queries = [f'{t["artist"]} {clean_title}', clean_title]
        if t.get("album"):
            queries.append(f'{clean_title} {t["album"]}')
        best, token = None, None
        for attempt, q in enumerate(dict.fromkeys(queries)):
            if attempt:
                print(f"   retrying with: {q!r}")
            token = client.call("POST", "/search", {"query": q, "mode": "global", "switch_page": False})["token"]
            time.sleep(args.wait)
            res = client.call("GET", f"/search/results?token={token}&limit=1000")
            try:
                client.call("POST", "/search/close", {"token": token})
            except Exception:  # plugin without /search/close: tab just stays open
                pass
            best = best_match(res["items"], t, prefs, avoid.get(key, ()))
            if best:
                break
            print(f'   no match ({res["total"]} raw results)')
        if not best:
            continue
        sc, idx, it = best
        if "1" not in (it.get("file_attributes") or {}):
            print("   (note: no length attribute, duration not verified)")
        print(f'   {sc:.0f}  [{describe(it)}] {it["username"]}: {it["file_path"]}')
        if args.go:
            r = client.call("POST", "/search/download", {"token": token, "index": idx})
            print(f'   queued={r["queued"]} duplicate={r["duplicate"]}')
            done[key] = {"user": it["username"], "path": it["file_path"]}
            if key in avoid:
                done[key]["tried"] = sorted(avoid[key] | {it["username"]})
            done_file.write_text(json.dumps(done, indent=2), encoding="utf-8")
