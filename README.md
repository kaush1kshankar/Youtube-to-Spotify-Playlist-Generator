# yt2spotify

Convert a country's top trending **YouTube Music** videos into a private Spotify playlist.

## Features

- YouTube trending fetch by ISO region code (`US`, `GB`, `IN`, ...), music category (`videoCategoryId=10`)
- Multi-strategy track extraction (yt-dlp metadata if available, description parsing, title parsing)
- Fuzzy Spotify matching with configurable threshold and penalties
- Playlist modes:
  - `create`: create a dated playlist
  - `sync`: reuse region playlist and avoid duplicates
- SQLite cache in user config dir
- Reporting to `runs/<timestamp>_<region>/` with JSON + CSV + summary
- CLI + importable Python API

## Requirements

- Python 3.11+
- Poetry

## Setup

```bash
poetry install
cp .env.example .env
```

Fill `.env`:

```dotenv
YOUTUBE_API_KEY=your_youtube_key
SPOTIFY_CLIENT_ID=your_spotify_app_client_id
SPOTIFY_REDIRECT_URI=http://127.0.0.1:8080/callback
```

## API Setup

### YouTube Data API

1. Create/choose a Google Cloud project.
2. Enable **YouTube Data API v3**.
3. Create an API key.
4. Put it in `YOUTUBE_API_KEY`.

### Spotify App (PKCE)

1. Create an app at <https://developer.spotify.com/dashboard>.
2. Add redirect URI (e.g. `http://127.0.0.1:8080/callback`).
3. Copy Client ID into `SPOTIFY_CLIENT_ID`.
4. No client secret is required.

Required scopes:
- `playlist-modify-private`
- `playlist-read-private`

## CLI usage

### Login

```bash
poetry run yt2spotify login
```

This opens browser auth, captures callback via a local server, and stores tokens at `~/.config/yt2spotify/token.json`.

### Run pipeline

```bash
poetry run yt2spotify run --region US
```

Example with all major options:

```bash
poetry run yt2spotify run \
  --region US \
  --limit 50 \
  --playlist-mode sync \
  --name "YouTube Trending Music (US)" \
  --spotify-market US \
  --use-ytdlp \
  --dry-run \
  --disable-skip-heuristics \
  --no-cache
```

### Doctor

```bash
poetry run yt2spotify doctor
```

### Cache commands

```bash
poetry run yt2spotify cache path
poetry run yt2spotify cache clear
```

## Library usage

```python
from yt2spotify.config import PipelineConfig
from yt2spotify.pipeline import run_pipeline

report = run_pipeline(
    PipelineConfig(
        region="US",
        limit=50,
        playlist_mode="sync",
        dry_run=True,
    )
)

print(report.summary.matched, report.output_dir)
```

## Reporting outputs

For each run:

- `report.json`
- `matched.csv`
- `unmatched.csv`
- `summary.txt`

## Troubleshooting

- **Redirect mismatch**: ensure `SPOTIFY_REDIRECT_URI` exactly matches app settings.
- **Missing scopes**: re-run `yt2spotify login` after updating app scopes.
- **429/rate limits**: tool retries with exponential backoff.
- **YouTube quota errors**: verify API enabled and quota status.
- **Low/no matches**: adjust thresholds and skip heuristics (`--disable-skip-heuristics`).

## Matching limitations

Metadata extraction is best-effort. YouTube titles can be noisy; ambiguous tracks may remain unmatched.
Tune acceptance thresholds/penalties in matcher config if you need stricter or looser behavior.

## Push helper

Use script:

```bash
./scripts/push_to_github.sh
```

It prompts for a remote URL and pushes the current branch.
