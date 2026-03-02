from yt2spotify.cache import Cache


def test_cache_roundtrip(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("yt2spotify.paths.cache_path", lambda: tmp_path / "cache.sqlite3")
    cache = Cache(enabled=True)
    cache.set_extraction("vid", {"artist": "A", "track": "T"})
    assert cache.get_extraction("vid") == {"artist": "A", "track": "T"}
    cache.set_playlist_for_region("US", "pid")
    assert cache.get_playlist_for_region("US") == "pid"
