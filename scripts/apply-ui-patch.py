#!/usr/bin/env python3
"""Patch xiaomusic Web settings with MusicDL fields (idempotent)."""

from pathlib import Path

MARKER = 'id="musicdl_enabled"'
SNIPPET = """
                        <p class="musicdl-settings-hint" style="margin:12px 0 8px;color:#666;font-size:13px;">
                            MusicDL 局域网音质测试（需已安装 xiaomusic-musicdl 桥接服务）
                        </p>
                        <label for="musicdl_enabled">启用 MusicDL 测试:</label>
                        <select id="musicdl_enabled">
                            <option value="true">true</option>
                            <option value="false" selected>false</option>
                        </select>
                        <label for="musicdl_bridge_url">MusicDL 桥接地址:</label>
                        <input id="musicdl_bridge_url" type="text" value="http://127.0.0.1:5051" />
                        <label for="musicdl_sources">MusicDL 音源 (MusicClient 名，逗号分隔):</label>
                        <input id="musicdl_sources" type="text" value="MiguMusicClient" placeholder="MiguMusicClient,BilibiliMusicClient" />
                        <label for="musicdl_fetch_timeout">下载超时 (秒):</label>
                        <input id="musicdl_fetch_timeout" type="number" value="70" />
                        <label for="musicdl_download_tts_msg">下载前语音文案 (留空不播报):</label>
                        <input id="musicdl_download_tts_msg" type="text" value="正在从测试音源下载，请稍候" />
"""

ANCHOR = (
    '                        <label for="keywords_playlist">播放列表口令:</label>\n'
)


def find_setting_html() -> Path:
    import xiaomusic

    return Path(xiaomusic.__file__).resolve().parent / "static/default/setting.html"


def main() -> int:
    path = find_setting_html()
    text = path.read_text(encoding="utf-8")
    if MARKER in text:
        print("UI already patched:", path)
        return 0
    if ANCHOR not in text:
        raise SystemExit(f"anchor not found in {path}")
    path.write_text(text.replace(ANCHOR, SNIPPET + ANCHOR), encoding="utf-8")
    print("patched", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())