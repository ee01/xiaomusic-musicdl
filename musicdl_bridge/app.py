"""FastAPI bridge: search + download to xiaomusic music dir."""

from __future__ import annotations

import os

import uvicorn
from fastapi import FastAPI, HTTPException, Query

from musicdl_bridge.worker import DEFAULT_SOURCES, SOURCE_ORDER, fetch_and_download

app = FastAPI(title="xiaomusic-musicdl-bridge", version="0.1.0")


def _download_root() -> str:
    base = os.environ.get(
        "XIAOMUSIC_DOWNLOAD_DIR",
        os.path.expanduser("~/xiaomusic/music/download/musicdl"),
    )
    os.makedirs(base, exist_ok=True)
    return base


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/sources")
def sources():
    return {
        "order": SOURCE_ORDER,
        "default_enabled": [s for s in SOURCE_ORDER if DEFAULT_SOURCES.get(s)],
    }


@app.get("/api/fetch")
def api_fetch(
    q: str = Query(..., description="搜索关键词"),
    sources: str | None = Query(None, description="逗号分隔 MusicClient 名"),
    timeout: float = Query(35.0, ge=10, le=120),
):
    result = fetch_and_download(
        q,
        _download_root(),
        sources=sources,
        per_source_timeout=timeout,
    )
    if not result.success:
        raise HTTPException(
            status_code=502,
            detail={
                "message": result.message,
                "keyword": result.keyword,
                "source": result.source,
            },
        )
    return {
        "success": True,
        "keyword": result.keyword,
        "source": result.source,
        "music_name": result.music_name,
        "file_path": result.file_path,
        "file_size": result.file_size,
        "duration_sec": result.duration_sec,
    }


def main():
    host = os.environ.get("MUSICDL_BRIDGE_HOST", "127.0.0.1")
    port = int(os.environ.get("MUSICDL_BRIDGE_PORT", "5051"))
    uvicorn.run(
        "musicdl_bridge.app:app",
        host=host,
        port=port,
        log_level="info",
    )


if __name__ == "__main__":
    main()