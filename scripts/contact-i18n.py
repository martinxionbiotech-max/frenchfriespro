#!/usr/bin/env python3
"""Contact 页决策内容的多语言版本：翻译缓存 + 注入。"""
import html as H
import json
import re
import sys
import urllib.request
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "scripts" / "contact-i18n.json"

SECTIONS = [
    ("What to include in your first inquiry",
     "To quote accurately we need five things: the cut and size (for example 9 mm straight cut), the pack format, the volume per shipment, the destination port and any certification your market requires. If you are still deciding the cut, send the application instead — foodservice, retail or further processing — and we will suggest two options with the trade-offs."),
    ("How quickly we reply",
     "We answer complete inquiries within one working day, and usually the same day during the Chinese working week. An inquiry that includes a specification and a volume gets a price band and a production slot; a general question gets a clarifying reply first."),
    ("Samples and documents",
     "Samples are available for qualified buyers. Alongside a sample we can send the product specification, the packing list, the HACCP certificate scope and a batch certificate of analysis. Certificates are released only for the site and product line that will actually supply the order, so the scope is confirmed before documents are issued."),
    ("Speak to a person",
     "If your question is technical, ask for the production contact rather than sales. That person can confirm blanching, coating and freezing parameters and tell you which part of the specification is negotiable."),
]

LANGS = {
    "zh": "Simplified Chinese", "ja": "Japanese", "ko": "Korean", "ru": "Russian",
    "ar": "Arabic", "es": "Spanish", "fr": "French", "de": "German", "pt": "Brazilian Portuguese",
}
CODE_MAP = {"zh-TW": "zh", "ru-RU": "ru", "pt-BR": "pt", "es-ES": "es", "fr-FR": "fr", "de-DE": "de", "ko-KR": "ko"}


def api_key():
    for line in open("/home/ubuntu/.hermes/.env"):
        if line.startswith("DEEPSEEK_API_KEY="):
            return line.split("=", 1)[1].strip()
    return ""


def translate(items, lang_name):
    body = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": (
                f"Translate each JSON array item into {lang_name}. Keep business tone and length. "
                "Return ONLY a JSON array of strings, same order."
            )},
            {"role": "user", "content": json.dumps(items, ensure_ascii=False)},
        ],
        "temperature": 0.2,
    }
    req = urllib.request.Request(
        "https://api.deepseek.com/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key()}"},
    )
    with urllib.request.urlopen(req, timeout=180) as r:
        data = json.loads(r.read())
    content = data["choices"][0]["message"]["content"]
    m = re.search(r"\[[\s\S]*\]", content)
    out = json.loads(m.group(0))
    if len(out) != len(items):
        raise ValueError("length mismatch")
    return out


def build():
    cache = {}
    for code, name in LANGS.items():
        flat = [s for pair in SECTIONS for s in pair]
        cache[code] = translate(flat, name)
        print(code, "ok", flush=True)
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1))
    print("cache written")


def inject(dist: Path):
    if not CACHE.exists():
        print("contact i18n: cache missing, skipped")
        return
    cache = json.loads(CACHE.read_text())
    base = dist / "contact-us" / "index.html"
    if not base.exists():
        return
    h = base.read_text(errors="ignore")
    alts = dict(re.findall(r'hreflang="([^"]+)" href="([^"]+)"', h))
    added = 0
    for raw_code, url in alts.items():
        code = CODE_MAP.get(raw_code, raw_code)
        if code not in cache:
            continue
        path = unquote(url.replace("https://frenchfriespro.com", "") or "/")
        f = dist / path.lstrip("/") / "index.html"
        if not f.exists():
            continue
        page = f.read_text(errors="ignore")
        if "data-contact-expand" in page:
            continue
        flat = cache[code]
        block = ['<section class="seo-expand" data-contact-expand>']
        for i in range(0, len(flat), 2):
            block.append(f"<h2>{H.escape(flat[i])}</h2>")
            block.append(f"<p>{H.escape(flat[i+1])}</p>")
        block.append("</section>\n")
        page = page.replace("</main>", "".join(block) + "</main>", 1)
        f.write_text(page)
        added += 1
    print(f"contact i18n blocks added: {added}")


if __name__ == "__main__":
    if "--build" in sys.argv:
        build()
    else:
        inject(Path(sys.argv[1] if len(sys.argv) > 1 else "dist").resolve())
