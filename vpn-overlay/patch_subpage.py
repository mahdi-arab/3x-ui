#!/usr/bin/env python3
"""Keep the Telegram button and Vazir font on the built subscription page."""

from __future__ import annotations

import base64
import sys
from pathlib import Path


def fail(message: str) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    if len(sys.argv) != 3:
        fail("usage: patch_subpage.py <subpage.html> <overlay-dir>")
    page_path = Path(sys.argv[1])
    overlay = Path(sys.argv[2])
    html = page_path.read_text(encoding="utf-8")
    if "</head>" not in html or "</body>" not in html:
        fail("built subpage.html is missing </head> or </body>")

    if 'id="subscription-vazir"' not in html:
        css = (overlay / "subscription-font.css").read_text(encoding="utf-8")
        font = base64.b64encode((overlay / "Vazir-Variable.woff2").read_bytes()).decode("ascii")
        css = css.replace("__VAZIR_FONT_URL__", "data:font/woff2;base64," + font)
        license_note = (overlay / "Vazir-OFL.txt").read_text(encoding="utf-8").splitlines()[0]
        style = (
            '  <style id="subscription-vazir">\n'
            f"/* {license_note} */\n"
            f"{css}"
            "  </style>\n"
        )
        html = html.replace("</head>", style + "</head>", 1)

    if "telegram-proxy-open" not in html:
        snippet = (overlay / "telegram-subscription.html").read_text(encoding="utf-8")
        html = html.replace("</body>", snippet + "\n</body>", 1)

    if 'id="subscription-vazir"' not in html or "باز کردن در تلگرام" not in html:
        fail("subscription page overlay did not land")
    page_path.write_text(html, encoding="utf-8")
    print(f"patched {page_path}")


if __name__ == "__main__":
    main()
