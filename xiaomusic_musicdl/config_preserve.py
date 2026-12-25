"""Preserve musicdl_* keys across xiaomusic Web saves (asdict drops unknown fields)."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict
from typing import Any

LOG = logging.getLogger("xiaomusic_musicdl")

MUSICDL_EXTRA_KEYS = (
    "musicdl_enabled",
    "musicdl_bridge_url",
    "musicdl_sources",
    "musicdl_fetch_timeout",
    "musicdl_download_tts_msg",
)


def _read_setting_json(config) -> dict:
    path = config.getsettingfile()
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def coerce_musicdl_value(key: str, value: Any) -> Any:
    if key == "musicdl_enabled":
        if isinstance(value, bool):
            return value
        return str(value).lower() in ("true", "1", "yes")
    if key == "musicdl_fetch_timeout":
        try:
            return int(value)
        except (TypeError, ValueError):
            return 70
    if value is None:
        return ""
    return value


def apply_musicdl_fields_from_dict(config, data: dict) -> None:
    for key in MUSICDL_EXTRA_KEYS:
        if key in data:
            setattr(config, key, coerce_musicdl_value(key, data[key]))


def enrich_getsetting(data: dict, config) -> dict:
    """Merge musicdl_* into /getsetting JSON for the Web form."""
    on_disk = _read_setting_json(config)
    for key in MUSICDL_EXTRA_KEYS:
        if hasattr(config, key) and getattr(config, key) is not None:
            data[key] = getattr(config, key)
        elif key in on_disk:
            data[key] = on_disk[key]
    return data


def enrich_save_payload(data: dict, config) -> dict:
    """Attach musicdl_* and other extension keys before writing setting.json."""
    on_disk = _read_setting_json(config)
    for key in MUSICDL_EXTRA_KEYS:
        if hasattr(config, key):
            data[key] = getattr(config, key)
        elif key in on_disk and key not in data:
            data[key] = on_disk[key]
    for key, value in on_disk.items():
        if key.startswith("musicdl_") and key not in data:
            data[key] = value
    return data


def install_config_patches() -> None:
    from xiaomusic.config_manager import ConfigManager
    from xiaomusic import xiaomusic as xm_module

    if getattr(ConfigManager, "_musicdl_patched", False):
        return

    _orig_save_cur = ConfigManager.save_cur_config
    _orig_do_save = ConfigManager.do_saveconfig
    _orig_saveconfig = xm_module.XiaoMusic.saveconfig

    def save_cur_config(self, devices):
        for did in self.config.devices.keys():
            deviceobj = devices.get(did)
            if deviceobj is not None:
                self.config.devices[did] = deviceobj.device
        data = asdict(self.config)
        data = enrich_save_payload(data, self.config)
        self.do_saveconfig(data)
        self.log.info("save_cur_config ok (musicdl extras preserved)")

    def do_saveconfig(self, data):
        data = enrich_save_payload(data, self.config)
        _orig_do_save(self, data)

    async def saveconfig(self, data):
        apply_musicdl_fields_from_dict(self.config, data)
        await _orig_saveconfig(self, data)

    ConfigManager.save_cur_config = save_cur_config
    ConfigManager.do_saveconfig = do_saveconfig
    xm_module.XiaoMusic.saveconfig = saveconfig
    ConfigManager._musicdl_patched = True
    LOG.info("xiaomusic_musicdl config preserve patches installed")


def _patch_system_getsetting(system_mod) -> None:
    if getattr(system_mod, "_musicdl_getsetting_patched", False):
        return

    _orig = system_mod.getsetting

    async def getsetting(need_device_list: bool = False):
        data = await _orig(need_device_list=need_device_list)
        from xiaomusic.api.dependencies import xiaomusic

        return enrich_getsetting(data, xiaomusic.getconfig())

    system_mod.getsetting = getsetting
    system_mod._musicdl_getsetting_patched = True
    LOG.info("xiaomusic_musicdl getsetting patch installed")


def install_register_routers_patch_on_http_init() -> None:
    """Wrap HttpInit so register_routers is patched after _state.initialize()."""
    import importlib

    api_app_module = importlib.import_module("xiaomusic.api.app")

    if getattr(api_app_module, "_musicdl_httpinit_patched", False):
        return

    _orig_http_init = api_app_module.HttpInit

    def HttpInit(xiaomusic_instance):
        from xiaomusic.api.dependencies import _state

        _state.initialize(xiaomusic_instance)

        import xiaomusic.api.routers as routers_pkg

        if not getattr(routers_pkg, "_musicdl_register_patched", False):
            _orig_register = routers_pkg.register_routers

            def register_routers(app):
                from xiaomusic.api.routers import system as system_mod

                _patch_system_getsetting(system_mod)
                for route in system_mod.router.routes:
                    if getattr(route, "path", None) == "/getsetting":
                        route.endpoint = system_mod.getsetting
                        break
                return _orig_register(app)

            routers_pkg.register_routers = register_routers
            routers_pkg._musicdl_register_patched = True
            LOG.info("xiaomusic_musicdl register_routers patch installed")

        _orig_http_init(xiaomusic_instance)

    api_app_module.HttpInit = HttpInit
    api_app_module._musicdl_httpinit_patched = True