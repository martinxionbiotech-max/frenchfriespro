#!/usr/bin/env python3
"""把英文立场块翻译成 9 种语言并注入对应规范页。

用法:
  python3 scripts/translate-stance.py --build   # 调 DeepSeek 生成缓存（一次性）
  python3 scripts/translate-stance.py dist      # 用缓存注入 dist（构建时运行）
"""
import html as H
import json
import os
import re
import sys
import urllib.request
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "scripts" / "stance-i18n.json"
STANCE = json.loads((ROOT / "scripts" / "stance.json").read_text())

LANGS = {
    "zh": ("Simplified Chinese", "我们的看法"),
    "ja": ("Japanese", "私たちの見解"),
    "ko": ("Korean", "우리의 견해"),
    "ru": ("Russian", "Наш взгляд"),
    "ar": ("Arabic", "رأينا"),
    "es": ("Spanish", "Nuestra opinión"),
    "fr": ("French", "Notre point de vue"),
    "de": ("German", "Unsere Sicht"),
    "pt": ("Brazilian Portuguese", "Nossa visão"),
}


def api_key():
    for line in open("/home/ubuntu/.hermes/.env"):
        if line.startswith("DEEPSEEK_API_KEY="):
            return line.split("=", 1)[1].strip()
    return ""


def translate_batch(texts, lang_name):
    body = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": (
                f"Translate each item of the JSON array into {lang_name}. "
                "Keep the meaning, the first-person plural business tone and a similar length. "
                "Return ONLY a JSON array of translated strings, same order, no commentary."
            )},
            {"role": "user", "content": json.dumps(texts, ensure_ascii=False)},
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
    content = data["choices"][0]["message"]["content"].strip()
    m = re.search(r"\[[\s\S]*\]", content)
    if not m:
        raise ValueError(f"no json array in response: {content[:200]}")
    out = json.loads(m.group(0))
    if len(out) != len(texts):
        raise ValueError(f"expected {len(texts)} items, got {len(out)}")
    return out


def build_cache():
    cache = {}
    for code, (lang_name, _) in LANGS.items():
        cache[code] = {}
        items = list(STANCE.items())
        for i in range(0, len(items), 7):
            chunk = items[i:i + 7]
            translated = translate_batch([t for _, t in chunk], lang_name)
            for (path, _), text in zip(chunk, translated):
                cache[code][path] = text
            print(f"{code}: {min(i + 7, len(items))}/{len(items)}", flush=True)
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1))
    print("cache written", CACHE)


def inject(dist: Path):
    if not CACHE.exists():
        print("i18n stance: cache missing, skipped (run --build once)")
        return
    cache = json.loads(CACHE.read_text())
    # 建立 页面URL -> canonical 路径
    canon = {}
    for f in dist.rglob("index.html"):
        h = f.read_text(errors="ignore")
        m = re.search(r'<link rel="canonical" href="([^"]+)"', h)
        if not m:
            continue
        rel = "/" + f.relative_to(dist).as_posix()
        url = rel[:-10]
        c = unquote(m.group(1))
        if c.startswith("https://frenchfriespro.com"):
            canon[url] = c[len("https://frenchfriespro.com"):] or "/"

    added = 0
    for code, texts in cache.items():
        heading = LANGS[code][1]
        for path, text in texts.items():
            src = f"/{code}{path}"
            target = canon.get(src)
            if not target:
                continue
            f = dist / target.lstrip("/") / "index.html"
            if not f.exists():
                continue
            h = f.read_text(errors="ignore")
            if "data-seo-stance" in h:
                continue
            block = (f'<section class="seo-stance" data-seo-stance>\n'
                     f"<h2>{H.escape(heading)}</h2>\n<p>{H.escape(text)}</p>\n</section>\n")
            h = h.replace("</main>", block + "</main>", 1)
            f.write_text(h)
            added += 1
    print(f"i18n stance blocks added: {added}")


if __name__ == "__main__":
    if "--build" in sys.argv:
        build_cache()
    else:
        inject(Path(sys.argv[1] if len(sys.argv) > 1 else "dist").resolve())
