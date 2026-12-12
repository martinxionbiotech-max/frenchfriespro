#!/usr/bin/env python3
"""给偏薄的商业/信任页追加决策型内容（只加 tail 段，不改原文）。"""
import re
import sys
from pathlib import Path

DIST = Path(sys.argv[1] if len(sys.argv) > 1 else "dist").resolve()
MARK = "data-seo-expand"

CONTACT = """
<section class="seo-expand" data-seo-expand>
<h2>What to include in your first inquiry</h2>
<p>To quote accurately we need five things: the cut and size (for example 9 mm straight cut), the pack format, the volume per shipment, the destination port and any certification your market requires. If you are still deciding the cut, send the application instead — foodservice, retail or further processing — and we will suggest two options with the trade-offs.</p>
<h2>How quickly we reply</h2>
<p>We answer complete inquiries within one working day, and usually the same day during the Chinese working week. An inquiry that includes a specification and a volume gets a price band and a production slot; a general question gets a clarifying reply first.</p>
<h2>Samples and documents</h2>
<p>Samples are available for qualified buyers. Alongside a sample we can send the product specification, the packing list, the HACCP certificate scope and a batch certificate of analysis. Certificates are released only for the site and product line that will actually supply the order, so the scope is confirmed before documents are issued.</p>
<h2>Speak to a person</h2>
<p>If your question is technical, ask for the production contact rather than sales. That person can confirm blanching, coating and freezing parameters and tell you which part of the specification is negotiable.</p>
</section>
"""

TARGETS = {
    "contact-us": CONTACT,
}

def main() -> None:
    added = 0
    for slug, block in TARGETS.items():
        f = DIST / slug / "index.html"
        if not f.exists():
            continue
        h = f.read_text(errors="ignore")
        if MARK in h:
            continue
        if "</main>" in h:
            h = h.replace("</main>", block + "</main>", 1)
            f.write_text(h)
            added += 1
    print(f"content expanded: {added}")

if __name__ == "__main__":
    main()
