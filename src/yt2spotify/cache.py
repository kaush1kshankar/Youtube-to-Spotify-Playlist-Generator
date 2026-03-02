from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass

from yt2spotify.paths import cache_path


@dataclass
class CacheEntry:
    key: str
    value: dict


class Cache:
    def __init__(self, enabled: bool = True) -> None:
        self._enabled = enabled
        self._path = cache_path()
        if enabled:
            self._init()

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self._path)

    def _init(self) -> None:
        with self._conn() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS extraction (video_id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
            conn.execute(
                "CREATE TABLE IF NOT EXISTS spotify_match (lookup_key TEXT PRIMARY KEY, payload TEXT NOT NULL)"
            )
            conn.execute(
                "CREATE TABLE IF NOT EXISTS playlist_region (region TEXT PRIMARY KEY, playlist_id TEXT NOT NULL)"
            )

    def clear(self) -> None:
        if self._path.exists():
            self._path.unlink()

    def get_extraction(self, video_id: str) -> dict | None:
        if not self._enabled:
            return None
        with self._conn() as conn:
            row = conn.execute("SELECT payload FROM extraction WHERE video_id = ?", (video_id,)).fetchone()
        return json.loads(row[0]) if row else None

    def set_extraction(self, video_id: str, payload: dict) -> None:
        if not self._enabled:
            return
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO extraction(video_id, payload) VALUES (?, ?)",
                (video_id, json.dumps(payload)),
            )

    def get_spotify_match(self, key: str) -> dict | None:
        if not self._enabled:
            return None
        with self._conn() as conn:
            row = conn.execute("SELECT payload FROM spotify_match WHERE lookup_key = ?", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def set_spotify_match(self, key: str, payload: dict) -> None:
        if not self._enabled:
            return
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO spotify_match(lookup_key, payload) VALUES (?, ?)",
                (key, json.dumps(payload)),
            )

    def get_playlist_for_region(self, region: str) -> str | None:
        if not self._enabled:
            return None
        with self._conn() as conn:
            row = conn.execute("SELECT playlist_id FROM playlist_region WHERE region = ?", (region,)).fetchone()
        return str(row[0]) if row else None

    def set_playlist_for_region(self, region: str, playlist_id: str) -> None:
        if not self._enabled:
            return
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO playlist_region(region, playlist_id) VALUES (?, ?)",
                (region, playlist_id),
            )

    @property
    def path(self) -> str:
        return str(self._path)
