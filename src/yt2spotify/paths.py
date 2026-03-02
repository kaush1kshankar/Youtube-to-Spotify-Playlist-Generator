from __future__ import annotations

from pathlib import Path


def config_dir() -> Path:
    return Path.home() / ".config" / "yt2spotify"


def ensure_config_dir() -> Path:
    path = config_dir()
    path.mkdir(parents=True, exist_ok=True)
    return path


def token_path() -> Path:
    return ensure_config_dir() / "token.json"


def cache_path() -> Path:
    return ensure_config_dir() / "cache.sqlite3"
