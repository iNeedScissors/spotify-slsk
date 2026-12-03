# spotify-slsk

Turn your Spotify playlists into Soulseek downloads. Export a playlist to CSV, convert it to JSON, and
`spotify-slsk` searches Soulseek through [Nicotine+](https://nicotine-plus.org/) for each track, picks the best
match and queues the download. Works on Linux, macOS and Windows (Python 3.9+).

## Requirements

1. **Nicotine+** running and logged in to Soulseek.
2. The **REST API plugin**: [palaueb/api-nicotine-plus](https://github.com/palaueb/api-nicotine-plus).
   Copy it into Nicotine+'s plugin folder, enable it in *Preferences → Plugins* and **set an `api_token`**
   (without a token, any website you visit can talk to the API).
   - Linux: `~/.local/share/nicotine/plugins/api-nicotine-plus/`
   - Windows: `%APPDATA%\nicotine\plugins\api-nicotine-plus\`
   - macOS: `~/Library/Application Support/nicotine/plugins/api-nicotine-plus/`
   - Optional: the plugin's `/search/close` endpoint lets this tool close the search tabs it opens.
3. Playlist exports from [Exportify](https://exportify.app) (CSV).

## Install

```bash
pipx install git+https://github.com/iNeedScissors/spotify-slsk
```

## Use

```bash
spotify-slsk convert tracks.json ~/Downloads/*.csv        # CSVs -> JSON (duplicates removed)

export NICOTINE_API_TOKEN='your-token'                     # PowerShell: $env:NICOTINE_API_TOKEN='...'
spotify-slsk fetch tracks.json --limit 5                   # dry run: shows what it would pick
spotify-slsk fetch tracks.json --go                        # queue the downloads
```

Check progress in Nicotine+'s *Downloads* tab. Re-running is safe: queued tracks are remembered and skipped.

### Options (`fetch`)

| Option | Default | Meaning |
|---|---|---|
| `--go` | off | Actually queue downloads (otherwise dry run) |
| `--formats` | `flac,mp3` | Allowed extensions, in order of preference |
| `--min-bitrate` | `256` | Minimum kbps for MP3s |
| `--wait` | `12` | Seconds to collect results per search |
| `--library DIR` | `~/Music` | Folder(s) checked for tracks you already own (repeatable) |
| `--no-library-check` | | Skip the "already have it" check |
| `--limit N` | | Only process the first N tracks |
| `--base`, `--token` | `http://127.0.0.1:12339`, env | API location / token |

### How it chooses a file

The artist and title must appear in the path, and (when the result reports it) the length must be within
6 seconds of the Spotify track. Higher scores go to preferred formats, a matching album folder, free upload slots,
short queues and fast peers; compilations, remixes and live versions are penalised. If the first search finds
nothing it retries with the title only, then title + album.

"Already have it" matching uses file/folder names and artist/title tags (read with mutagen, cached in the app data
directory), so odd file names can slip through.

State (`done.json`, tag cache) lives in `~/.local/share/spotify-slsk` (Linux),
`~/Library/Application Support/spotify-slsk` (macOS) or `%APPDATA%\spotify-slsk` (Windows).

## Development

```bash
pip install -e .
python -m unittest discover -s tests
```

## Disclaimer

Only download music you have the right to. You are responsible for what you fetch and share on Soulseek.
This project is not affiliated with Spotify, Soulseek or Nicotine+.
