"""Start xiaomusic with musicdl hooks (drop-in for xiaomusic CLI)."""

from __future__ import annotations

import sys


def main():
    from xiaomusic_musicdl import bootstrap

    bootstrap.run()


if __name__ == "__main__":
    main()
    sys.exit(0)