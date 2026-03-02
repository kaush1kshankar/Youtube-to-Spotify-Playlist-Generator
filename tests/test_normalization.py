from yt2spotify.utils import normalize_text, strip_noise


def test_normalize_text() -> None:
    assert normalize_text("A  –  B") == "a - b"


def test_strip_noise() -> None:
    assert strip_noise("Artist - Track (Official Video)") == "artist - track"
