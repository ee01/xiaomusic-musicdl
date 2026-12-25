#!/usr/bin/env python3
"""Apply recommended musicdl test settings to ~/xiaomusic/conf/setting.json."""

import json
import sys
from pathlib import Path

SETTING = Path.home() / "xiaomusic/conf/setting.json"


def main():
    d = json.loads(SETTING.read_text(encoding="utf-8"))
    d["musicdl_enabled"] = True
    d["musicdl_bridge_url"] = "http://127.0.0.1:5051"
    d["musicdl_sources"] = d.get("musicdl_sources") or "MiguMusicClient"
    d["musicdl_fetch_timeout"] = int(d.get("musicdl_fetch_timeout") or 70)
    d["enable_pull_ask"] = True
    # 播放口令沿用设置页「播放歌曲口令」keywords_play，由 hook 映射到 musicdl_play
    cmds = {c for c in (d.get("active_cmd") or "").split(",") if c}
    cmds.add("musicdl_play")
    d["active_cmd"] = ",".join(sorted(cmds))
    SETTING.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    print("updated", SETTING)
    kp = d.get("keywords_play", "播放歌曲,放歌曲")
    print("voice: 小爱同学，" + kp.split(",")[0].strip() + "<歌名>")
    print("(edit keywords_play in 设置 -> 语音命令 -> 播放歌曲口令)")


if __name__ == "__main__":
    main()
    sys.exit(0)