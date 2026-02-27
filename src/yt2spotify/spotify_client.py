from __future__ import annotations

import json
import secrets
import time
import webbrowser
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

try:
    import spotipy
    from spotipy.oauth2 import SpotifyPKCE
except Exception:  # pragma: no cover
    spotipy = None
    SpotifyPKCE = None

from yt2spotify.paths import token_path
from yt2spotify.utils import with_backoff

SCOPES = "playlist-modify-private playlist-read-private"


@dataclass
class SpotifyTrack:
    track_id: str
    name: str
    artist: str
    uri: str
    popularity: int
    duration_ms: int
    available_markets: list[str]


class TokenStore:
    def load(self) -> dict[str, str] | None:
        path = token_path()
        if not path.exists():
            return None
        return json.loads(path.read_text())

    def save(self, payload: dict[str, str]) -> None:
        path = token_path()
        path.write_text(json.dumps(payload, indent=2))


class SpotifyClient:
    def __init__(self, client_id: str, redirect_uri: str, token_store: TokenStore | None = None) -> None:
        if spotipy is None or SpotifyPKCE is None:
            raise RuntimeError("spotipy is not installed")
        self._store = token_store or TokenStore()
        self._oauth = SpotifyPKCE(client_id=client_id, redirect_uri=redirect_uri, scope=SCOPES)
        self._client = spotipy.Spotify(auth_manager=self._oauth)

    def ensure_login(self) -> None:
        token = self._store.load()
        if token:
            return
        raise RuntimeError("Spotify token missing. Run `yt2spotify login`.")

    def interactive_login(self) -> None:
        state = secrets.token_urlsafe(12)
        auth_url = self._oauth.get_authorize_url(state=state)
        code = _capture_auth_code(auth_url, self._oauth.redirect_uri, state)
        token_info = self._oauth.get_access_token(code=code, check_cache=False)
        serializable = {k: v for k, v in token_info.items() if isinstance(v, (str, int, float, bool))}
        self._store.save(serializable)

    def me(self) -> dict:
        return self._client.me()

    def search_tracks(self, query: str, market: str | None, limit: int = 10) -> list[SpotifyTrack]:
        def _call() -> dict:
            return self._client.search(q=query, type="track", limit=limit, market=market)

        response = with_backoff(_call)
        tracks = response.get("tracks", {}).get("items", [])
        mapped: list[SpotifyTrack] = []
        for item in tracks:
            artists = item.get("artists", [])
            mapped.append(
                SpotifyTrack(
                    track_id=item["id"],
                    name=item["name"],
                    artist=artists[0]["name"] if artists else "",
                    uri=item["uri"],
                    popularity=item.get("popularity", 0),
                    duration_ms=item.get("duration_ms", 0),
                    available_markets=item.get("available_markets", []),
                )
            )
        return mapped

    def get_or_create_playlist(self, user_id: str, name: str, description: str) -> tuple[str, str]:
        playlists = self._client.current_user_playlists(limit=50).get("items", [])
        for playlist in playlists:
            if playlist["name"] == name and playlist.get("owner", {}).get("id") == user_id:
                return playlist["id"], playlist.get("external_urls", {}).get("spotify", "")
        playlist = self._client.user_playlist_create(user=user_id, name=name, public=False, description=description)
        return playlist["id"], playlist.get("external_urls", {}).get("spotify", "")

    def playlist_track_ids(self, playlist_id: str) -> set[str]:
        tracks = self._client.playlist_items(playlist_id=playlist_id, fields="items(track(id)),next", limit=100)
        out: set[str] = set()
        while True:
            for item in tracks.get("items", []):
                track = item.get("track") or {}
                if track.get("id"):
                    out.add(track["id"])
            next_url = tracks.get("next")
            if not next_url:
                break
            tracks = self._client.next(tracks)
        return out

    def add_tracks(self, playlist_id: str, uris: list[str]) -> None:
        for idx in range(0, len(uris), 100):
            batch = uris[idx : idx + 100]
            self._client.playlist_add_items(playlist_id, batch)


def _capture_auth_code(auth_url: str, redirect_uri: str, expected_state: str) -> str:
    parsed = urlparse(redirect_uri)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 8080
    path = parsed.path
    payload: dict[str, str] = {}

    class CallbackHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            params = parse_qs(urlparse(self.path).query)
            payload["code"] = params.get("code", [""])[0]
            payload["state"] = params.get("state", [""])[0]
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Authorization successful. You can close this tab.")

        def log_message(self, format: str, *args: object) -> None:
            return

    server = HTTPServer((host, port), CallbackHandler)
    webbrowser.open(auth_url)
    started = time.time()
    while "code" not in payload:
        server.handle_request()
        if time.time() - started > 180:
            raise RuntimeError("Timed out waiting for Spotify callback")
    if payload.get("state") != expected_state:
        raise RuntimeError("State mismatch during Spotify login")
    if not payload.get("code"):
        raise RuntimeError("Missing code in Spotify callback")
    if not path:
        raise RuntimeError("Invalid redirect URI path")
    return payload["code"]
