from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from yt2spotify.config import MatchRow, PipelineReport


def report_output_dir(region: str) -> Path:
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    path = Path("runs") / f"{timestamp}_{region}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_report_files(report: PipelineReport) -> None:
    out = Path(report.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(report.model_dump_json(indent=2))
    _write_rows_csv(out / "matched.csv", report.matched)
    _write_rows_csv(out / "unmatched.csv", report.unmatched)
    summary = report.summary
    summary_text = (
        f"Region: {summary.region}\n"
        f"Total videos: {summary.total_videos}\n"
        f"Extracted: {summary.extracted}\n"
        f"Matched: {summary.matched}\n"
        f"Unmatched: {summary.unmatched}\n"
        f"Playlist URL: {summary.playlist_url or 'N/A'}\n"
    )
    (out / "summary.txt").write_text(summary_text)


def _write_rows_csv(path: Path, rows: list[MatchRow]) -> None:
    columns = [
        "youtube_video_id",
        "youtube_title",
        "artist",
        "track",
        "extraction_source",
        "extraction_confidence",
        "match_score",
        "spotify_track_id",
        "spotify_track_name",
        "spotify_artist_name",
        "reason",
    ]
    with path.open("w", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow(row.model_dump())
