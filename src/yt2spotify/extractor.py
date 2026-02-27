from __future__ import annotations

import re
from dataclasses import dataclass

from yt2spotify.utils import strip_noise

BLOCKLIST_KEYWORDS = {
    "reaction",
    "interview",
    "podcast",
    "trailer",
    "teaser",
    "review",
}


@dataclass
class ExtractedTrack:
    artist: str
    track: str
    confidence: float
    source: str


def should_skip_video(title: str, description: str, disable_skip_heuristics: bool = False) -> bool:
    if disable_skip_heuristics:
        return False
    hay = f"{title} {description}".lower()
    return any(keyword in hay for keyword in BLOCKLIST_KEYWORDS)


def extract_track_artist(title: str, description: str, ytdlp_payload: dict | None = None) -> ExtractedTrack | None:
    if ytdlp_payload and ytdlp_payload.get("track") and ytdlp_payload.get("artist"):
        return ExtractedTrack(
            artist=str(ytdlp_payload["artist"]).strip(),
            track=str(ytdlp_payload["track"]).strip(),
            confidence=0.95,
            source="ytdlp",
        )

    provided = _extract_from_provided_description(description)
    if provided:
        return provided

    title_parse = _extract_from_title(title)
    if title_parse:
        return title_parse
    return None


def _extract_from_provided_description(description: str) -> ExtractedTrack | None:
    lines = [line.strip() for line in description.splitlines() if line.strip()]
    if any("provided to youtube by" in line.lower() for line in lines):
        for line in lines:
            if "·" in line:
                parts = [strip_noise(p).title() for p in line.split("·")]
                if len(parts) >= 2:
                    return ExtractedTrack(artist=parts[0], track=parts[1], confidence=0.85, source="description")
    return None


def _extract_from_title(title: str) -> ExtractedTrack | None:
    cleaned = strip_noise(title)
    patterns = [r"^(?P<artist>.+?)\s[-|]\s(?P<track>.+)$", r"^(?P<track>.+?)\sby\s(?P<artist>.+)$"]
    for pattern in patterns:
        match = re.match(pattern, cleaned, flags=re.IGNORECASE)
        if match:
            artist = _normalize_artist(match.group("artist"))
            track = _normalize_track(match.group("track"))
            if artist and track:
                return ExtractedTrack(artist=artist, track=track, confidence=0.7, source="title")
    return None


def _normalize_artist(value: str) -> str:
    return _cleanup(value)


def _normalize_track(value: str) -> str:
    value = re.sub(r"\((feat\.|ft\.|featuring).+?\)", "", value, flags=re.IGNORECASE)
    return _cleanup(value)


def _cleanup(value: str) -> str:
    value = value.replace(" x ", " & ")
    value = re.sub(r"\s+", " ", value)
    return value.strip(" -|[]() ").title()
