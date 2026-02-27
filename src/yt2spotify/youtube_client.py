from __future__ import annotations

from dataclasses import dataclass
from typing import Any

try:
    from googleapiclient.discovery import build
except Exception:  # pragma: no cover
    build = None

from yt2spotify.utils import with_backoff


@dataclass
class YouTubeVideo:
    video_id: str
    title: str
    description: str
    channel_title: str
    duration_seconds: int | None = None


class YouTubeClient:
    def __init__(self, api_key: str) -> None:
        if build is None:
            raise RuntimeError("google-api-python-client is not installed")
        self._service = build("youtube", "v3", developerKey=api_key)

    def fetch_trending_music(self, region: str, limit: int) -> list[YouTubeVideo]:
        results: list[YouTubeVideo] = []
        next_page_token: str | None = None
        remaining = limit
        while remaining > 0:
            page_size = min(50, remaining)

            def _call() -> dict[str, Any]:
                return (
                    self._service.videos()
                    .list(
                        part="snippet,contentDetails",
                        chart="mostPopular",
                        regionCode=region,
                        videoCategoryId="10",
                        maxResults=page_size,
                        pageToken=next_page_token,
                    )
                    .execute()
                )

            response = with_backoff(_call)
            items = response.get("items", [])
            for item in items:
                snippet = item.get("snippet", {})
                content = item.get("contentDetails", {})
                results.append(
                    YouTubeVideo(
                        video_id=item["id"],
                        title=snippet.get("title", ""),
                        description=snippet.get("description", ""),
                        channel_title=snippet.get("channelTitle", ""),
                        duration_seconds=_parse_iso8601_duration(content.get("duration", "")),
                    )
                )
            remaining -= len(items)
            next_page_token = response.get("nextPageToken")
            if not next_page_token:
                break
        return results[:limit]


def _parse_iso8601_duration(value: str) -> int | None:
    import re

    match = re.fullmatch(r"PT(?:(\d+)M)?(?:(\d+)S)?", value)
    if not match:
        return None
    mins = int(match.group(1) or 0)
    secs = int(match.group(2) or 0)
    return mins * 60 + secs
