from __future__ import annotations

import re
import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")

NOISE_TOKENS = [
    "official video",
    "lyrics",
    "lyric video",
    "visualizer",
    "live",
    "hd",
    "4k",
    "mv",
]


def normalize_text(value: str) -> str:
    cleaned = value.lower().replace("–", "-").replace("—", "-")
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def strip_noise(value: str) -> str:
    out = normalize_text(value)
    for token in NOISE_TOKENS:
        out = re.sub(rf"\b{re.escape(token)}\b", "", out)
    out = re.sub(r"\s+", " ", out).strip(" -|[]()")
    return out


def with_backoff(func: Callable[[], T], retries: int = 4, base_delay: float = 0.5) -> T:
    for attempt in range(retries + 1):
        try:
            return func()
        except Exception:
            if attempt == retries:
                raise
            time.sleep(base_delay * (2**attempt))
    raise RuntimeError("unreachable")
