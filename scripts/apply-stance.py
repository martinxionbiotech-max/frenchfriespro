#!/usr/bin/env python3
"""给英文编辑内容页追加 'In our view' 立场块（幂等）。"""
import html as H
import json
import re
import sys
from pathlib import Path

DIST = Path(sys.argv[1] if len(sys.argv) > 1 else "dist").resolve()
DATA = Path(__file__).with_name("stance.json")
MARK = "data-seo-stance"

def main() -> None:
    data = json.loads(DATA.read_text())
    added = missing = 0
    for url, text in data.items():
        f = DIST / url.lstrip("/") / "index.html"
        if not f.exists():
            missing += 1
            continue
        html = f.read_text(errors="ignore")
        if MARK in html:
            continue
        block = (
            f'<section class="seo-stance" {MARK}>\n'
            f"<h2>In our view</h2>\n<p>{H.escape(text)}</p>\n</section>\n"
        )
        if "</main>" in html:
            html = html.replace("</main>", block + "</main>", 1)
        else:
            html += block
        f.write_text(html)
        added += 1
    print(f"stance blocks added: {added} | missing pages: {missing}")

if __name__ == "__main__":
    main()
