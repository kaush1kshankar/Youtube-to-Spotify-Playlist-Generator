from yt2spotify.config import PipelineConfig
from yt2spotify.pipeline import run_pipeline
from yt2spotify.youtube_client import YouTubeVideo


class FakeYT:
    def fetch_trending_music(self, region: str, limit: int) -> list[YouTubeVideo]:
        return [YouTubeVideo(video_id="v1", title="Artist - Song", description="", channel_title="c")]


class FakeSpotify:
    pass


def test_pipeline_dry_run(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("YOUTUBE_API_KEY", "x")
    monkeypatch.setattr("yt2spotify.pipeline.YouTubeClient", lambda api_key: FakeYT())
    monkeypatch.chdir(tmp_path)
    report = run_pipeline(PipelineConfig(region="US", dry_run=True))
    assert report.summary.total_videos == 1
    assert (tmp_path / "runs").exists()
