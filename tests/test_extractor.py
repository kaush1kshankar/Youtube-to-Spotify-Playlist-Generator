from yt2spotify.extractor import extract_track_artist, should_skip_video


def test_extract_from_title() -> None:
    out = extract_track_artist("Artist - Song (Official Video)", "")
    assert out is not None
    assert out.artist == "Artist"
    assert out.track == "Song"


def test_extract_from_description() -> None:
    description = "Provided to YouTube by Example\nArtist · Song"
    out = extract_track_artist("whatever", description)
    assert out is not None
    assert out.source == "description"


def test_skip_heuristics() -> None:
    assert should_skip_video("Podcast reaction to song", "", False)
    assert not should_skip_video("Podcast reaction to song", "", True)
