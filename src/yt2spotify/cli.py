from __future__ import annotations

import os

import typer
try:
    from dotenv import load_dotenv
except Exception:  # pragma: no cover
    def load_dotenv() -> None:
        return

from yt2spotify.cache import Cache
from yt2spotify.config import PipelineConfig, PlaylistMode
from yt2spotify.paths import cache_path, token_path
from yt2spotify.pipeline import run_pipeline
from yt2spotify.spotify_client import SpotifyClient

app = typer.Typer(help="Convert YouTube trending music videos into Spotify playlists")
cache_app = typer.Typer(help="Cache utilities")
app.add_typer(cache_app, name="cache")


@app.command()
def login() -> None:
    """Authenticate with Spotify via PKCE."""
    load_dotenv()
    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    redirect_uri = os.getenv("SPOTIFY_REDIRECT_URI")
    if not client_id or not redirect_uri:
        raise typer.BadParameter("SPOTIFY_CLIENT_ID and SPOTIFY_REDIRECT_URI are required")
    client = SpotifyClient(client_id=client_id, redirect_uri=redirect_uri)
    client.interactive_login()
    typer.echo(f"Spotify login successful. Token stored at {token_path()}")


@app.command()
def run(
    region: str = typer.Option(..., "--region"),
    limit: int = typer.Option(50, "--limit"),
    playlist_mode: PlaylistMode = typer.Option(PlaylistMode.sync, "--playlist-mode"),
    name: str | None = typer.Option(None, "--name"),
    spotify_market: str | None = typer.Option(None, "--spotify-market"),
    use_ytdlp: bool = typer.Option(False, "--use-ytdlp"),
    dry_run: bool = typer.Option(False, "--dry-run"),
    disable_skip_heuristics: bool = typer.Option(False, "--disable-skip-heuristics"),
    no_cache: bool = typer.Option(False, "--no-cache"),
    verbose: bool = typer.Option(False, "--verbose"),
) -> None:
    """Run end-to-end sync pipeline."""
    config = PipelineConfig(
        region=region,
        limit=limit,
        playlist_mode=playlist_mode,
        playlist_name=name,
        spotify_market=spotify_market,
        use_ytdlp=use_ytdlp,
        dry_run=dry_run,
        disable_skip_heuristics=disable_skip_heuristics,
        no_cache=no_cache,
        verbose=verbose,
    )
    report = run_pipeline(config)
    typer.echo(f"Run complete. Matched {report.summary.matched}/{report.summary.total_videos}")
    typer.echo(f"Reports: {report.output_dir}")


@app.command()
def doctor() -> None:
    """Check environment variables, tokens and basic connectivity."""
    load_dotenv()
    issues: list[str] = []
    if not os.getenv("YOUTUBE_API_KEY"):
        issues.append("Missing YOUTUBE_API_KEY")
    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    redirect_uri = os.getenv("SPOTIFY_REDIRECT_URI")
    if not client_id or not redirect_uri:
        issues.append("Missing SPOTIFY_CLIENT_ID or SPOTIFY_REDIRECT_URI")
    if not token_path().exists():
        issues.append("Spotify token not found. Run `yt2spotify login`.")

    if not issues and client_id and redirect_uri:
        try:
            SpotifyClient(client_id, redirect_uri).me()
        except Exception as exc:  # noqa: BLE001
            issues.append(f"Spotify check failed: {type(exc).__name__}")

    if issues:
        for issue in issues:
            typer.echo(f"[WARN] {issue}")
        raise typer.Exit(code=1)

    typer.echo("Doctor checks passed.")


@cache_app.command("clear")
def cache_clear() -> None:
    cache = Cache(enabled=True)
    cache.clear()
    typer.echo("Cache cleared")


@cache_app.command("path")
def cache_path_cmd() -> None:
    typer.echo(str(cache_path()))
