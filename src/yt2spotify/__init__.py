"""yt2spotify package."""

__all__ = ["run_pipeline"]
__version__ = "0.1.0"


def run_pipeline(*args, **kwargs):
    from yt2spotify.pipeline import run_pipeline as _run_pipeline

    return _run_pipeline(*args, **kwargs)
