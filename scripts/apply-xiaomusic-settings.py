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
    # 避免「播放晴天」命中裸口令「播放」走 yt-dlp/本地模糊搜，必须带「播放歌曲」
    d["keywords_play"] = "播放歌曲,放歌曲"
    d["user_key_word_dict"] = {
        "播放歌曲": "musicdl_play",
        "放歌曲": "musicdl_play",
    }
    cmds = {c for c in (d.get("active_cmd") or "").split(",") if c}
    cmds.add("musicdl_play")
    d["active_cmd"] = ",".join(sorted(cmds))
    SETTING.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    print("updated", SETTING)
    print("voice phrase: 小爱同学，播放歌曲<歌名>")


if __name__ == "__main__":
    main()
    sys.exit(0)