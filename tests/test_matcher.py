from yt2spotify.extractor import ExtractedTrack
from yt2spotify.matcher import choose_best_match
from yt2spotify.spotify_client import SpotifyTrack


def test_choose_best_match() -> None:
    extracted = ExtractedTrack(artist="Artist", track="Song", confidence=0.8, source="title")
    candidates = [
        SpotifyTrack(
            track_id="1",
            name="Song",
            artist="Artist",
            uri="spotify:track:1",
            popularity=50,
            duration_ms=200000,
            available_markets=["US"],
        ),
        SpotifyTrack(
            track_id="2",
            name="Song (Karaoke)",
            artist="Random",
            uri="spotify:track:2",
            popularity=50,
            duration_ms=200000,
            available_markets=["US"],
        ),
    ]
    result = choose_best_match(extracted, candidates, min_score=60, youtube_duration_seconds=200)
    assert result.track is not None
    assert result.track.track_id == "1"
