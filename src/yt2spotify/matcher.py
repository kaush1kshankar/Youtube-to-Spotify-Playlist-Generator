from __future__ import annotations

from dataclasses import dataclass

try:
    from rapidfuzz import fuzz
except Exception:  # pragma: no cover
    from difflib import SequenceMatcher

    class _Fuzz:
        @staticmethod
        def token_set_ratio(a: str, b: str) -> float:
            return SequenceMatcher(None, a, b).ratio() * 100

    fuzz = _Fuzz()

from yt2spotify.extractor import ExtractedTrack
from yt2spotify.spotify_client import SpotifyTrack
from yt2spotify.utils import normalize_text

PENALTY_WORDS = {"karaoke", "cover", "tribute", "remix"}


@dataclass
class MatchResult:
    track: SpotifyTrack | None
    score: float
    reason: str


def choose_best_match(
    extracted: ExtractedTrack,
    candidates: list[SpotifyTrack],
    min_score: float,
    youtube_duration_seconds: int | None,
) -> MatchResult:
    if not candidates:
        return MatchResult(track=None, score=0.0, reason="no_candidates")
    best: tuple[SpotifyTrack, float] | None = None
    for candidate in candidates:
        score = _score_candidate(extracted, candidate, youtube_duration_seconds)
        if best is None or score > best[1]:
            best = (candidate, score)
    assert best is not None
    if best[1] < min_score:
        return MatchResult(track=None, score=best[1], reason="below_threshold")
    return MatchResult(track=best[0], score=best[1], reason="matched")


def _score_candidate(extracted: ExtractedTrack, candidate: SpotifyTrack, youtube_duration_seconds: int | None) -> float:
    track_score = fuzz.token_set_ratio(normalize_text(extracted.track), normalize_text(candidate.name))
    artist_score = fuzz.token_set_ratio(normalize_text(extracted.artist), normalize_text(candidate.artist))
    combined = (track_score * 0.7) + (artist_score * 0.25) + (candidate.popularity * 0.05)

    yt_text = normalize_text(f"{extracted.artist} {extracted.track}")
    sp_text = normalize_text(f"{candidate.artist} {candidate.name}")
    if any(p in sp_text and p not in yt_text for p in PENALTY_WORDS):
        combined -= 15

    if youtube_duration_seconds and candidate.duration_ms:
        spotify_seconds = candidate.duration_ms / 1000
        mismatch = abs(spotify_seconds - youtube_duration_seconds) / max(youtube_duration_seconds, 1)
        if mismatch > 0.25:
            combined -= 10
    return max(0.0, min(100.0, combined))
