#!/usr/bin/env python3
"""Fail the fork build if the panel bundle still ships sponsor or donate ads."""

from __future__ import annotations

import sys
from pathlib import Path


FORBIDDEN = (
    "donate.sanaei.dev",
    "MHSanaei/sponsors",
    "login-sponsor",
)


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    if not root.is_dir():
        print(f"missing dist directory: {root}", file=sys.stderr)
        raise SystemExit(1)
    hits: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in {".js", ".html", ".css"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for needle in FORBIDDEN:
            if needle == "login-sponsor" and path.suffix.lower() == ".css":
                continue
            if needle in text:
                hits.append(f"{path.relative_to(root)}: {needle}")
    if hits:
        print("panel bundle still contains sponsor or donate ads:", file=sys.stderr)
        print("\n".join(hits), file=sys.stderr)
        raise SystemExit(1)
    print(f"no sponsor or donate ads in {root}")


if __name__ == "__main__":
    main()
