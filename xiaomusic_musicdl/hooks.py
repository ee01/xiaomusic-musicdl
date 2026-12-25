"""Patch xiaomusic at runtime for musicdl LAN tests."""

from __future__ import annotations

import asyncio
import json
import logging
import os
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

LOG = logging.getLogger("xiaomusic_musicdl")

_installed = False


def _cfg_bool(config: Any, key: str, default: bool = False) -> bool:
    v = getattr(config, key, None)
    if v is None and hasattr(config, "__dict__"):
        v = config.__dict__.get(key)
    if isinstance(v, bool):
        return v
    if isinstance(v, str):
        return v.lower() in ("true", "1", "yes")
    return default


def _cfg_str(config: Any, key: str, default: str) -> str:
    v = getattr(config, key, None)
    if v is None and hasattr(config, "__dict__"):
        v = config.__dict__.get(key)
    return str(v) if v else default


def _bridge_fetch(config: Any, keyword: str) -> dict:
    base = _cfg_str(
        config, "musicdl_bridge_url", "http://127.0.0.1:5051"
    ).rstrip("/")
    sources = _cfg_str(config, "musicdl_sources", "MiguMusicClient")
    timeout = float(_cfg_str(config, "musicdl_fetch_timeout", "45") or "45")
    qs = urlencode({"q": keyword, "sources": sources, "timeout": timeout})
    url = f"{base}/api/fetch?{qs}"
    req = Request(url, method="GET")
    with urlopen(req, timeout=timeout + 15) as resp:
        return json.loads(resp.read().decode())


def install(xm: Any) -> None:
    """Attach musicdl_play to an initialized XiaoMusic instance."""
    global _installed
    if _installed:
        return

    async def musicdl_play(self, did: str = "", arg1: str = "", **kwargs):
        if not _cfg_bool(self.config, "musicdl_enabled", False):
            return await self.online_play(did, arg1, **kwargs)

        oms = self.online_music_service
        await oms._before_play(did)
        parts = (arg1 or "").split("|")
        search_key = (parts[0] or "").strip()
        name = (parts[1].strip() if len(parts) > 1 else search_key) or search_key
        if not name:
            return await self.handle_fatal_error(
                did, "小Music没有听到搜索歌名哦，请重试。"
            )

        self.log.info(
            f"[musicdl] fetch keyword={name} sources={_cfg_str(self.config, 'musicdl_sources', '')}"
        )
        tts = _cfg_str(
            self.config,
            "musicdl_download_tts_msg",
            "正在从测试音源下载，请稍候",
        ).strip()
        if tts:
            await self.do_tts(did, tts)
        try:
            data = await asyncio.to_thread(_bridge_fetch, self.config, name)
        except HTTPError as e:
            body = e.read().decode(errors="replace")
            self.log.error(f"[musicdl] bridge HTTP {e.code}: {body}")
            return await self.handle_fatal_error(
                did, f"小Music从测试音源获取{name}失败"
            )
        except (URLError, TimeoutError, json.JSONDecodeError) as e:
            self.log.error(f"[musicdl] bridge error: {e}")
            return await self.handle_fatal_error(
                did, "小Music测试音源服务未就绪，请先启动 musicdl 桥接"
            )

        music_name = data.get("music_name") or ""
        if not music_name:
            return await self.handle_fatal_error(
                did, f"小Music没找到关于{name}的歌曲"
            )

        try:
            self.music_library.gen_all_music_list()
        except Exception as err:
            self.log.warning(f"[musicdl] refresh list: {err}")

        base = os.path.splitext(os.path.basename(music_name))[0]
        names = self.music_library.find_real_music_name(base, n=3)
        play_name = names[0] if names else base

        self.log.info(
            f"[musicdl] playing local '{play_name}' (file={music_name}) "
            f"source={data.get('source')} size={data.get('file_size')}"
        )
        return await self.device_manager.devices[did].playlocal(play_name)

    xm.__class__.musicdl_play = musicdl_play
    _installed = True
    LOG.info("xiaomusic_musicdl hooks installed (musicdl_play)")


def apply_musicdl_play_keywords(config: Any) -> None:
    """Map xiaomusic「播放歌曲口令」(keywords_play) to musicdl_play when enabled."""
    if not _cfg_bool(config, "musicdl_enabled", False):
        return
    if not hasattr(config, "key_word_dict"):
        return
    raw = _cfg_str(config, "keywords_play", "播放歌曲,放歌曲")
    order = list(getattr(config, "key_match_order", []) or [])
    for key in raw.split(","):
        key = key.strip()
        if not key:
            continue
        config.key_word_dict[key] = "musicdl_play"
        if key in order:
            order.remove(key)
        order.insert(0, key)
    config.key_match_order = order
    LOG.info("[musicdl] voice keywords from keywords_play -> musicdl_play: %s", raw)


def load_extra_config_from_json(config: Any, conf_path: str) -> None:
    """Apply musicdl_* keys from setting.json even if Config dataclass has no fields."""
    path = os.path.join(conf_path, "setting.json")
    if not os.path.isfile(path):
        return
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return
    for key in (
        "musicdl_enabled",
        "musicdl_bridge_url",
        "musicdl_sources",
        "musicdl_fetch_timeout",
        "musicdl_download_tts_msg",
    ):
        if key in data:
            setattr(config, key, data[key])
    apply_musicdl_play_keywords(config)


def after_config_init(config: Any) -> None:
    """Called after Config.init() rebuilds key_word_dict from setting fields."""
    conf_path = getattr(config, "conf_path", None) or ""
    if conf_path:
        load_extra_config_from_json(config, conf_path)
    else:
        apply_musicdl_play_keywords(config)