"""Bootstrap: load xiaomusic CLI after registering musicdl hooks."""

from __future__ import annotations

import asyncio

from xiaomusic import cli as xm_cli
from xiaomusic.xiaomusic import XiaoMusic

from xiaomusic_musicdl.hooks import install, load_extra_config_from_json

_orig_init = XiaoMusic.__init__


def _patched_init(self, *args, **kwargs):
    _orig_init(self, *args, **kwargs)
    if getattr(self, "config", None) and getattr(self.config, "conf_path", None):
        load_extra_config_from_json(self.config, self.config.conf_path)
    install(self)


def run():
    XiaoMusic.__init__ = _patched_init
    xm_cli.main()


if __name__ == "__main__":
    run()