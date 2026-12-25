"""Bootstrap: load xiaomusic CLI after registering musicdl hooks."""

from __future__ import annotations

from xiaomusic import cli as xm_cli
from xiaomusic.config import Config
from xiaomusic.xiaomusic import XiaoMusic

from xiaomusic_musicdl.hooks import after_config_init, install, load_extra_config_from_json

_orig_xm_init = XiaoMusic.__init__
_orig_config_init = Config.init


def _patched_config_init(self):
    _orig_config_init(self)
    after_config_init(self)


def _patched_init(self, *args, **kwargs):
    _orig_xm_init(self, *args, **kwargs)
    if getattr(self, "config", None) and getattr(self.config, "conf_path", None):
        load_extra_config_from_json(self.config, self.config.conf_path)
    install(self)


def run():
    Config.init = _patched_config_init
    XiaoMusic.__init__ = _patched_init
    xm_cli.main()


if __name__ == "__main__":
    run()