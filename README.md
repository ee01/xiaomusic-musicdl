# xiaomusic-musicdl（局域网音质测试）

把 [musicdl](https://github.com/CharlesPikachu/musicdl) 的「搜索 → 下载到本地 → 小爱从局域网 URL 播放」接到现有 [xiaomusic](https://github.com/hanxi/xiaomusic) 上，用于**本机/局域网真机对比音质**，不改造 MusicFree / LXServer 插件体系。

## 架构（推荐方案）

| 组件 | 作用 |
|------|------|
| `musicdl_bridge`（:5051） | 调用 musicdl 解析直链并**落盘**到 `~/xiaomusic/music/download/musicdl/` |
| `xiaomusic_musicdl`（运行时 hook） | 给 xiaomusic 增加口令 `musicdl_play`：桥接取歌 → 刷新曲库 → `playlocal` |

**为何不做成 MusicFree 式 JS 插件：** musicdl 是 Python 库、搜索慢（逐条解析 URL），更适合独立进程 + 下载后本地播放；塞进 Node 插件运行器成本高、也难排查。

**为何暂不 fork 整仓：** 上游 xiaomusic 已停更；本仓库用 **hook 注入**，升级 pip 版 xiaomusic 后只需重装本包。若你要长期二开，可把 hook 合并进 `~/git/xiaomusic` fork（GitHub 连通后 `fork` + cherry-pick 本目录 `hooks.py` 逻辑即可）。

## 安装

```bash
/Users/esone.qiu/xiaomusic/venv/bin/pip install -e ~/git/xiaomusic-musicdl
```

## 配置（`~/xiaomusic/conf/setting.json`）

```json
"musicdl_enabled": true,
"musicdl_bridge_url": "http://127.0.0.1:5051",
"musicdl_sources": "MiguMusicClient",
"musicdl_fetch_timeout": 45,
"keywords_play": "播放歌曲,放歌曲"
```

`musicdl_enabled` 为 true 时，会**自动把「播放歌曲口令」`keywords_play` 里的每一项**映射到 `musicdl_play`（与 xiaomusic 设置页 **语音命令 → 播放歌曲口令** 同源，无需再写 `user_key_word_dict`）。

`musicdl_sources` 为逗号分隔的 `MusicClient` 名，按顺序尝试，例如：

- 测试音质：`MiguMusicClient`（示例播放器默认）
- 对比：`BilibiliMusicClient`
- 多源：`MiguMusicClient,BilibiliMusicClient`

关闭测试：设 `"musicdl_enabled": false` 或把口令改回 `online_play`。

## 启动

1. 桥接服务（LaunchAgent 或手动）：

   ```bash
   XIAOMUSIC_DOWNLOAD_DIR=~/xiaomusic/music/download/musicdl \
     /Users/esone.qiu/xiaomusic/venv/bin/xiaomusic-musicdl-bridge
   ```

2. xiaomusic 用 hook 入口（替换原 `xiaomusic` 命令）：

   ```bash
   /Users/esone.qiu/xiaomusic/venv/bin/xiaomusic-musicdl --config ~/xiaomusic/conf/setting.json
   ```

3. 对小爱说：**「小爱同学，播放歌曲晴天」**（需保持「获取对话记录」开启）。

首次搜歌可能要 **15～40 秒**（musicdl 解析直链），音箱会先听到提示音，再开始播本地文件。

## 接口自测

```bash
curl -s 'http://127.0.0.1:5051/api/fetch?q=晴天&sources=MiguMusicClient' | python3 -m json.tool
```

## 免责声明

仅供你在局域网内做技术测试。请遵守各平台服务条款与著作权规定；商业平台非官方解析可能随时失效。