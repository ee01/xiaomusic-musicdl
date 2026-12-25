"""Sync search + download via musicdl (for LAN quality tests)."""

from __future__ import annotations

import os
import re
import threading
import time
from dataclasses import dataclass
from typing import Any

import requests
from musicdl import musicdl

DEFAULT_SOURCES = {
    "MiguMusicClient": True,
    "NeteaseMusicClient": False,
    "KuwoMusicClient": False,
    "QQMusicClient": False,
    "BilibiliMusicClient": False,
}

SOURCE_ORDER = [
    "MiguMusicClient",
    "BilibiliMusicClient",
    "NeteaseMusicClient",
    "KuwoMusicClient",
    "QQMusicClient",
]

_client_lock = threading.Lock()
_client: musicdl.MusicClient | None = None
_client_sources: tuple[str, ...] = ()


def _safe_filename(text: str, max_len: int = 80) -> str:
    text = re.sub(r'[\\/:*?"<>|]', "_", (text or "").strip())
    text = re.sub(r"\s+", " ", text)
    return (text[:max_len] or "track").strip("._")


@dataclass
class FetchResult:
    success: bool
    message: str = ""
    keyword: str = ""
    source: str = ""
    music_name: str = ""
    file_path: str = ""
    file_size: int = 0
    duration_sec: float | None = None


class _NullProgress:
    def add_task(self, *a, **k):
        return 0

    def update(self, *a, **k):
        pass

    def advance(self, *a, **k):
        pass

    def __getattr__(self, _):
        return lambda *a, **k: None


def _get_client(sources: list[str]) -> musicdl.MusicClient:
    global _client, _client_sources
    key = tuple(sources)
    with _client_lock:
        if _client is None or _client_sources != key:
            cfg = {
                s: {"search_size_per_source": 6, "disable_print": True}
                for s in sources
            }
            _client = musicdl.MusicClient(
                music_sources=list(sources),
                init_music_clients_cfg=cfg,
            )
            _client_sources = key
        return _client


def _resolve_sources(raw: str | None) -> list[str]:
    if not raw:
        return [s for s in SOURCE_ORDER if DEFAULT_SOURCES.get(s)]
    picked = [s.strip() for s in raw.split(",") if s.strip()]
    valid = [s for s in SOURCE_ORDER if s in picked]
    return valid or [s for s in SOURCE_ORDER if DEFAULT_SOURCES.get(s)]


def _search_first_song(
    client: musicdl.MusicClient, source: str, keyword: str, timeout: float
) -> Any | None:
    """Use musicdl.MusicClient.search and pick first track with a download URL."""
    deadline = time.time() + timeout
    try:
        raw = client.search(keyword=keyword)
    except Exception:
        return None
    songs: list = []
    if isinstance(raw, dict):
        songs = raw.get(source) or []
        if not songs:
            for v in raw.values():
                if isinstance(v, list) and v:
                    songs = v
                    break
    elif isinstance(raw, list):
        songs = raw
    for item in songs:
        url = getattr(item, "download_url", None)
        if isinstance(url, str) and url.startswith("http"):
            return item
    if songs and time.time() <= deadline:
        return songs[0]
    return None


def _download_song(
    song_info: Any,
    headers: dict,
    cookies: dict,
    dest_path: str,
) -> bool:
    url = getattr(song_info, "download_url", None)
    if not isinstance(url, str) or not url.startswith("http"):
        return False
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    tmp = dest_path + ".part"
    try:
        with requests.get(
            url,
            headers=headers,
            cookies=cookies,
            stream=True,
            timeout=(10, 120),
            verify=False,
        ) as resp:
            resp.raise_for_status()
            with open(tmp, "wb") as fp:
                for chunk in resp.iter_content(chunk_size=256 * 1024):
                    if chunk:
                        fp.write(chunk)
        os.replace(tmp, dest_path)
        return True
    except Exception:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
        return False


def fetch_and_download(
    keyword: str,
    download_root: str,
    *,
    sources: str | None = None,
    per_source_timeout: float = 35.0,
) -> FetchResult:
    keyword = (keyword or "").strip()
    if not keyword:
        return FetchResult(False, "keyword empty")

    source_list = _resolve_sources(sources)
    song_info = None
    used_source = ""
    for source in source_list:
        try:
            client = _get_client([source])
        except Exception as e:
            continue
        song_info = _search_first_song(
            client, source, keyword, timeout=per_source_timeout
        )
        if song_info is not None:
            used_source = source
            break

    if song_info is None:
        return FetchResult(
            False,
            "no track resolved (try other source or keyword)",
            keyword=keyword,
        )

    title = str(getattr(song_info, "song_name", "") or "未知曲目")
    singer = str(getattr(song_info, "singers", "") or "未知艺人")
    ext = str(getattr(song_info, "ext", "") or "mp3").lstrip(".").lower() or "mp3"
    fname = f"{_safe_filename(title)} - {_safe_filename(singer)}.{ext}"
    music_name = fname
    dest = os.path.join(download_root, fname)

    mc = client.music_clients[used_source]
    headers = dict(getattr(mc, "default_download_headers", {}) or {})
    headers.update(dict(getattr(song_info, "default_download_headers", {}) or {}))
    cookies = dict(getattr(mc, "default_download_cookies", {}) or {})
    cookies.update(dict(getattr(song_info, "default_download_cookies", {}) or {}))

    if not _download_song(song_info, headers, cookies, dest):
        return FetchResult(
            False,
            "download failed (no url or upstream error)",
            keyword=keyword,
            source=used_source,
            music_name=music_name,
        )

    size = os.path.getsize(dest) if os.path.exists(dest) else 0
    dur = getattr(song_info, "duration", None)
    duration_sec = None
    if dur is not None:
        try:
            duration_sec = float(dur)
        except (TypeError, ValueError):
            duration_sec = None

    return FetchResult(
        True,
        "ok",
        keyword=keyword,
        source=used_source,
        music_name=music_name,
        file_path=dest,
        file_size=size,
        duration_sec=duration_sec,
    )