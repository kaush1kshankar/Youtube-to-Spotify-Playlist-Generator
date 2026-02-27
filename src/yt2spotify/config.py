from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class PlaylistMode(str, Enum):
    create = "create"
    sync = "sync"


@dataclass
class PipelineConfig:
    region: str
    limit: int = 50
    playlist_mode: PlaylistMode = PlaylistMode.sync
    playlist_name: str | None = None
    playlist_description: str | None = None
    spotify_market: str | None = None
    use_ytdlp: bool = False
    dry_run: bool = False
    disable_skip_heuristics: bool = False
    no_cache: bool = False
    verbose: bool = False
    min_match_score: float = 72.0

    def __post_init__(self) -> None:
        self.region = self.region.upper()
        if not re.fullmatch(r"[A-Z]{2}", self.region):
            raise ValueError("Region must be a valid ISO 3166-1 alpha-2 code")
        if self.limit < 1 or self.limit > 200:
            raise ValueError("limit must be between 1 and 200")
        if isinstance(self.playlist_mode, str):
            self.playlist_mode = PlaylistMode(self.playlist_mode)

    def resolved_playlist_name(self) -> str:
        return self.playlist_name or f"YouTube Trending Music ({self.region})"

    def resolved_playlist_description(self) -> str:
        if self.playlist_description:
            return self.playlist_description
        return f"Auto-generated from YouTube trending music for {self.region} at {datetime.utcnow().isoformat()}Z"

    def resolved_spotify_market(self) -> str:
        return (self.spotify_market or self.region).upper()


@dataclass
class PipelineSummary:
    region: str
    total_videos: int
    extracted: int
    matched: int
    unmatched: int
    playlist_id: str | None = None
    playlist_url: str | None = None


@dataclass
class MatchRow:
    youtube_video_id: str
    youtube_title: str
    artist: str | None = None
    track: str | None = None
    extraction_source: str | None = None
    extraction_confidence: float = 0.0
    match_score: float = 0.0
    spotify_track_id: str | None = None
    spotify_track_name: str | None = None
    spotify_artist_name: str | None = None
    reason: str | None = None

    def model_dump(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PipelineReport:
    config: PipelineConfig
    summary: PipelineSummary
    matched: list[MatchRow] = field(default_factory=list)
    unmatched: list[MatchRow] = field(default_factory=list)
    output_dir: str = ""

    def model_dump(self) -> dict[str, Any]:
        return {
            "config": asdict(self.config),
            "summary": asdict(self.summary),
            "matched": [row.model_dump() for row in self.matched],
            "unmatched": [row.model_dump() for row in self.unmatched],
            "output_dir": self.output_dir,
        }

    def model_dump_json(self, indent: int = 2) -> str:
        return json.dumps(self.model_dump(), indent=indent)
