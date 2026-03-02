from __future__ import annotations

import os
from dataclasses import asdict

try:
    from dotenv import load_dotenv
except Exception:  # pragma: no cover
    def load_dotenv() -> None:
        return


from yt2spotify.cache import Cache
from yt2spotify.config import MatchRow, PipelineConfig, PipelineReport, PipelineSummary
from yt2spotify.extractor import extract_track_artist, should_skip_video
from yt2spotify.matcher import choose_best_match
from yt2spotify.reporting import report_output_dir, write_report_files
from yt2spotify.spotify_client import SpotifyClient
from yt2spotify.utils import normalize_text
from yt2spotify.youtube_client import YouTubeClient


def run_pipeline(config: PipelineConfig) -> PipelineReport:
    load_dotenv()
    youtube_key = os.getenv("YOUTUBE_API_KEY")
    if not youtube_key:
        raise RuntimeError("Missing env var: YOUTUBE_API_KEY")

    spotify_client_id = os.getenv("SPOTIFY_CLIENT_ID")
    spotify_redirect_uri = os.getenv("SPOTIFY_REDIRECT_URI")
    if not config.dry_run and (not spotify_client_id or not spotify_redirect_uri):
        raise RuntimeError("Missing SPOTIFY_CLIENT_ID or SPOTIFY_REDIRECT_URI")

    cache = Cache(enabled=not config.no_cache)
    yt_client = YouTubeClient(api_key=youtube_key)
    videos = yt_client.fetch_trending_music(config.region, config.limit)

    spotify_client: SpotifyClient | None = None
    user_id: str | None = None
    playlist_id: str | None = None
    playlist_url: str | None = None
    existing_ids: set[str] = set()

    if not config.dry_run:
        assert spotify_client_id and spotify_redirect_uri
        spotify_client = SpotifyClient(spotify_client_id, spotify_redirect_uri)
        spotify_client.ensure_login()
        me = spotify_client.me()
        user_id = me["id"]
        name = config.resolved_playlist_name()
        description = config.resolved_playlist_description()
        if config.playlist_mode.value == "sync":
            cached_playlist = cache.get_playlist_for_region(config.region)
            if cached_playlist:
                playlist_id = cached_playlist
        if playlist_id and spotify_client:
            existing_ids = spotify_client.playlist_track_ids(playlist_id)
            playlist_url = f"https://open.spotify.com/playlist/{playlist_id}"
        else:
            playlist_id, playlist_url = spotify_client.get_or_create_playlist(user_id, name, description)
            cache.set_playlist_for_region(config.region, playlist_id)
            existing_ids = spotify_client.playlist_track_ids(playlist_id)

    matched_rows: list[MatchRow] = []
    unmatched_rows: list[MatchRow] = []
    to_add_uris: list[str] = []

    market = config.resolved_spotify_market()

    for video in videos:
        try:
            if should_skip_video(video.title, video.description, config.disable_skip_heuristics):
                unmatched_rows.append(
                    MatchRow(
                        youtube_video_id=video.video_id,
                        youtube_title=video.title,
                        reason="skipped_by_heuristics",
                    )
                )
                continue

            cached = cache.get_extraction(video.video_id)
            extracted = extract_track_artist(video.title, video.description)
            if not extracted and cached:
                extracted = extract_track_artist("", "", cached)
            if not extracted:
                unmatched_rows.append(
                    MatchRow(
                        youtube_video_id=video.video_id,
                        youtube_title=video.title,
                        reason="extraction_failed",
                    )
                )
                continue
            cache.set_extraction(video.video_id, asdict(extracted))

            row = MatchRow(
                youtube_video_id=video.video_id,
                youtube_title=video.title,
                artist=extracted.artist,
                track=extracted.track,
                extraction_source=extracted.source,
                extraction_confidence=extracted.confidence,
            )

            if config.dry_run:
                row.reason = "dry_run"
                unmatched_rows.append(row)
                continue

            assert spotify_client is not None
            lookup_key = f"{normalize_text(extracted.artist)}::{normalize_text(extracted.track)}::{market}"
            cached_match = cache.get_spotify_match(lookup_key)
            if cached_match:
                score = float(cached_match.get("score", 0))
                track_id = cached_match.get("track_id")
                if track_id and score >= config.min_match_score and track_id not in existing_ids:
                    row.match_score = score
                    row.spotify_track_id = track_id
                    row.spotify_track_name = cached_match.get("track_name")
                    row.spotify_artist_name = cached_match.get("artist_name")
                    row.reason = "matched_from_cache"
                    matched_rows.append(row)
                    to_add_uris.append(cached_match["uri"])
                    existing_ids.add(track_id)
                    continue

            queries = [
                f'track:"{extracted.track}" artist:"{extracted.artist}"',
                f'"{extracted.track}" "{extracted.artist}"',
                extracted.track,
            ]
            candidates = []
            for query in queries:
                candidates = spotify_client.search_tracks(query, market=market, limit=10)
                if candidates:
                    break
            if not candidates:
                candidates = spotify_client.search_tracks(extracted.track, market=None, limit=10)
            result = choose_best_match(extracted, candidates, config.min_match_score, video.duration_seconds)
            row.match_score = result.score
            if not result.track:
                row.reason = result.reason
                unmatched_rows.append(row)
                continue
            row.spotify_track_id = result.track.track_id
            row.spotify_track_name = result.track.name
            row.spotify_artist_name = result.track.artist
            row.reason = result.reason
            matched_rows.append(row)
            cache.set_spotify_match(
                lookup_key,
                {
                    "track_id": result.track.track_id,
                    "track_name": result.track.name,
                    "artist_name": result.track.artist,
                    "uri": result.track.uri,
                    "score": result.score,
                },
            )
            if result.track.track_id not in existing_ids:
                to_add_uris.append(result.track.uri)
                existing_ids.add(result.track.track_id)
        except Exception as exc:
            unmatched_rows.append(
                MatchRow(
                    youtube_video_id=video.video_id,
                    youtube_title=video.title,
                    reason=f"processing_error:{type(exc).__name__}",
                )
            )

    if not config.dry_run and spotify_client and playlist_id and to_add_uris:
        spotify_client.add_tracks(playlist_id, to_add_uris)

    summary = PipelineSummary(
        region=config.region,
        total_videos=len(videos),
        extracted=len(matched_rows) + len([r for r in unmatched_rows if r.artist and r.track]),
        matched=len(matched_rows),
        unmatched=len(unmatched_rows),
        playlist_id=playlist_id,
        playlist_url=playlist_url,
    )
    output_dir = report_output_dir(config.region)
    report = PipelineReport(
        config=config,
        summary=summary,
        matched=matched_rows,
        unmatched=unmatched_rows,
        output_dir=str(output_dir),
    )
    write_report_files(report)
    return report
