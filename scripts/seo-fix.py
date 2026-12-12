#!/usr/bin/env python3
"""构建后 SEO/AIO 修复层（只改 dist，不改 src/html 原文）。

覆盖审计清单：
  2 标题收敛  3 描述重写  4 图片 alt  5 H1 修正  6 分页 noindex
  1 sitemap 重建（只保留 self-canonical 且 index 的页面）
  7 llms.txt + 每页 index.md 侧车
  9 同文异 URL 由 canonical + sitemap 处理（不删页）
"""
from __future__ import annotations

import html as H
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

DIST = Path(sys.argv[1] if len(sys.argv) > 1 else "dist").resolve()
SITE = "https://frenchfriespro.com"
CJK_LANGS = {"zh", "ja", "ko"}
PAG_SEGMENTS = {"page", "página", "pagina", "seite", "страница", "頁", "페이지", "ページ", "صفحه"}


def is_pagination(url: str) -> bool:
    segs = [unquote(s) for s in url.split("/") if s]
    for i, s in enumerate(segs):
        if s.isdigit() and i > 0 and segs[i - 1] in PAG_SEGMENTS:
            return True
    return False
LANG_PREFIXES = {"ar", "de", "es", "fr", "ja", "ko", "pt", "ru", "zh"}
CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")
WORD_RE = re.compile(r"[^\W\d_]+", re.UNICODE)


def lang_of(url: str) -> str:
    seg = [s for s in url.split("/") if s]
    return seg[0] if seg and seg[0] in LANG_PREFIXES else "en"


def url_of(f: Path) -> str:
    rel = f.relative_to(DIST).as_posix()
    if rel.endswith("/index.html"):
        return "/" + rel[: -len("index.html")]
    return "/" + rel


def clean_text(raw: str) -> str:
    raw = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"<[^>]+>", " ", raw)
    raw = H.unescape(raw)
    return re.sub(r"\s+", " ", raw).strip()


def esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def clamp_desc(text: str, lang: str) -> str:
    d = clean_desc(text)
    if lang in CJK_LANGS:
        return fit_cjk(d) if len(CJK_RE.findall(d)) > 90 else d
    if lang in ("ru", "ar"):
        return fit_words(d)
    return fit_latin(d)


def main_text(html: str) -> str:
    m = re.search(r"<main\b[^>]*>(.*?)</main>", html, re.S | re.I)
    body = m.group(1) if m else html
    body = re.sub(r"<section[^>]*data-seo-stance[^>]*>.*?</section>", " ", body, flags=re.S | re.I)
    body = re.sub(r"<(header|footer|nav)\b.*?</\1>", " ", body, flags=re.S | re.I)
    return clean_text(body)


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?。！？])\s+", text)
    out = []
    for s in parts:
        s = s.strip(" -–—|")
        if len(s) >= 30 and not re.match(r"^(home|خانه|startseite|inicio|accueil|главная|首页|ホーム|홈)\b", s, re.I):
            out.append(s)
    return out


def fit_latin(text: str, lo=140, hi=155) -> str:
    if lo <= len(text) <= hi:
        return text
    out = ""
    for s in sentences(text):
        if len(out) + len(s) + 1 > hi:
            break
        out = (out + " " + s).strip()
        if len(out) >= lo:
            break
    if len(out) >= lo:
        return out[:hi].rsplit(" ", 1)[0] if len(out) > hi else out
    # 单句过长：按词边界截到 hi，再回退到 >= lo
    words = text.split()
    cand = ""
    for w in words:
        if len(cand) + len(w) + 1 > hi:
            break
        cand = (cand + " " + w).strip()
    return cand if len(cand) >= lo else (cand or text)[:hi]


def fit_words(text: str, lo=18, hi=28) -> str:
    ws = WORD_RE.findall(text)
    if lo <= len(ws) <= hi:
        return text
    acc = []
    for s in sentences(text):
        for w in s.split():
            acc.append(w)
            if len(acc) >= hi:
                break
        if len(acc) >= lo:
            break
    return " ".join(acc[:hi]) if acc else " ".join(ws[:hi])


def fit_cjk(text: str, lo=40, hi=90) -> str:
    chars = CJK_RE.findall(text)
    if lo <= len(chars) <= hi:
        return text
    if len(chars) < lo:
        return text
    # 按字截断到句子边界
    out = ""
    for s in sentences(text):
        if len(CJK_RE.findall(out + s)) > hi:
            break
        out += s
        if len(CJK_RE.findall(out)) >= lo:
            break
    if len(CJK_RE.findall(out)) >= lo:
        return out
    return "".join(chars[:hi])


def clean_desc(text: str) -> str:
    t = re.sub(r"\s+", " ", text).strip()
    t = re.sub(r"^\s*\d+[.)、．]\s*", "", t)
    t = re.sub(r"^(はじめに|introduction|einleitung|introducción|introdução|введение|مقدمة|引言|はじめに)[:：\s-]*", "", t, flags=re.I)
    t = re.sub(r"[.。]+$", "", t).strip()
    t = re.sub(r"\s+([,.;:!?])", r"\1", t)
    return t


def make_desc(html: str, title: str, lang: str) -> str:
    text = main_text(html)
    if lang in CJK_LANGS:
        d = fit_cjk(text)
    elif lang in ("ru", "ar"):
        d = fit_words(text)
    else:
        d = fit_latin(text)
    d = clean_desc(d)
    if len(d) < 20:
        d = clean_desc(title + ". " + d)
    return d


def shorten_title(title: str, lang: str) -> str:
    t = re.sub(r"\s+", " ", H.unescape(title)).strip()
    if len(t) <= 60:
        return t
    # 去掉结尾品牌段
    parts = re.split(r"\s+[|\-–—]\s+", t)
    if len(parts) > 1:
        for cut in range(len(parts) - 1, 0, -1):
            cand = (" - ".join(parts[:cut])).strip(" -–—|")
            if 18 <= len(cand) <= 60:
                return cand
    if len(t) > 60:
        # 先按标点断句
        m = re.match(r"^(.{25,60}?)[.!?。！？|–—-]\s", t)
        if m:
            return m.group(1).strip()
        cut = t[:60]
        cut = cut.rsplit(" ", 1)[0] if " " in cut else cut
        return cut.strip(" -–—|")
    return t


def with_brand(title: str, lang: str) -> str:
    if "dinweys" in title.lower() or len(title) >= 40:
        return title
    return f"{title} | Dinweys"


def ensure_alt(tag: str, page_title: str) -> str:
    m = re.search(r'\bsrc="([^"]+)"', tag)
    src = unquote(m.group(1)) if m else ""
    name = Path(urlparse(src).path).name
    stem = re.sub(r"-\d+x\d+(?=\.)", "", Path(name).stem)
    stem = re.sub(r"[-_]+", " ", stem).strip()
    alt = stem or page_title
    alt = alt[:120]
    if re.search(r"\balt=", tag):
        return re.sub(r'\balt="[^"]*"', f'alt="{esc(alt)}"', tag)
    body = tag[:-1].rstrip()
    if body.endswith("/"):
        body = body[:-1].rstrip()
    return body + f' alt="{esc(alt)}">'


def main() -> None:
    pages = []
    for f in DIST.rglob("*.html"):
        if "/theme/" in f.as_posix():
            continue
        raw = f.read_text(errors="ignore")
        if re.search(r'http-equiv=["\']?refresh', raw, re.I):
            continue
        pages.append((f, raw))

    fixed_title = fixed_desc = fixed_h1 = fixed_alt = fixed_robots = 0
    records = []

    for f, html in pages:
        url = url_of(f)
        lang = lang_of(url)
        tm = re.search(r"<title>(.*?)</title>", html, re.S | re.I)
        title = H.unescape(tm.group(1)).strip() if tm else ""
        changed = False

        # 1) 标题
        if title:
            new = with_brand(shorten_title(title, lang), lang)
            if new != title:
                html = re.sub(r"<title>.*?</title>", f"<title>{esc(new)}</title>", html, count=1, flags=re.S | re.I)
                title = new
                fixed_title += 1
                changed = True
        records.append([f, lang, url, title])

        # 2) 描述
        dm = re.search(r'<meta\s+name="description"\s+content="(.*?)"\s*/?>', html, re.S | re.I)
        desc = H.unescape(dm.group(1)).strip() if dm else ""
        ok = False
        if desc:
            if lang in CJK_LANGS:
                ok = 40 <= len(CJK_RE.findall(desc)) <= 90
            elif lang in ("ru", "ar"):
                ok = 18 <= len(WORD_RE.findall(desc)) <= 28
            else:
                ok = 140 <= len(desc) <= 155
        if not ok:
            newdesc = make_desc(html, title, lang)
            if newdesc and newdesc != desc:
                tag = f'<meta name="description" content="{esc(newdesc)}">'
                if dm:
                    html = html[: dm.start()] + tag + html[dm.end() :]
                else:
                    html = html.replace("</head>", tag + "\n</head>", 1)
                fixed_desc += 1
                changed = True

        # 3) H1
        h1s = re.findall(r"<h1\b[^>]*>.*?</h1>", html, re.S | re.I)
        if len(h1s) == 0:
            body_class = re.search(r'<body[^>]*class="([^"]*)"', html, re.I)
            is_archive = bool(body_class and re.search(r"\b(archive|blog)\b", body_class.group(1)))
            m2 = re.search(r"<h2\b[^>]*>.*?</h2>", html, re.S | re.I)
            if m2 and not is_archive:
                block = m2.group(0)
                block = re.sub(r"^<h2", "<h1", block, flags=re.I)
                block = re.sub(r"</h2>$", "</h1>", block, flags=re.I)
                html = html[: m2.start()] + block + html[m2.end() :]
            else:
                h1 = f'<h1 class="seo-page-title">{esc(title)}</h1>'
                html = re.sub(r"(<main\b[^>]*>)", lambda m: m.group(1) + h1, html, count=1, flags=re.I)
            fixed_h1 += 1
            changed = True
        elif len(h1s) > 1:
            seen = 0

            def demote(m):
                nonlocal seen
                seen += 1
                if seen == 1:
                    return m.group(0)
                return re.sub(r"^<h1", "<h2", re.sub(r"</h1>$", "</h2>", m.group(0), flags=re.I), flags=re.I)

            html = re.sub(r"<h1\b[^>]*>.*?</h1>", demote, html, flags=re.S | re.I)
            fixed_h1 += 1
            changed = True

        # 4) 图片 alt
        alt_count = 0

        def alt_repl(m):
            nonlocal alt_count
            tag = m.group(0)
            if re.search(r'\balt="[^"]+"', tag):
                return tag
            alt_count += 1
            return ensure_alt(tag, title)

        html = re.sub(r"<img\b[^>]*>", alt_repl, html, flags=re.I)
        fixed_alt += alt_count

        # 5) 分页 noindex
        if is_pagination(url):
            rm = re.search(r'<meta\s+name="robots"\s+content="([^"]*)"', html, re.I)
            if rm:
                if "noindex" not in rm.group(1).lower():
                    html = html[: rm.start()] + '<meta name="robots" content="noindex, follow">' + html[rm.end() :]
                    fixed_robots += 1
            else:
                html = html.replace("</head>", '<meta name="robots" content="noindex, follow">\n</head>', 1)
                fixed_robots += 1

        if changed or alt_count:
            f.write_text(html)

    # 1b) 同语言内重复标题去重：追加该页 slug，保持 ≤60 字符
    groups = {}
    for rec in records:
        groups.setdefault((rec[1], rec[3]), []).append(rec)
    for (lang, t), recs in groups.items():
        if len(recs) < 2 or not t:
            continue
        used = set()
        for rec in recs:
            f, _, url, _ = rec
            seg = [s for s in unquote(url).split("/") if s]
            slug = seg[-1] if seg else lang
            if slug.isdigit() and len(seg) > 1:
                slug = seg[-2]
            suffix = re.sub(r"[-_]+", " ", unquote(slug)).strip()[:24]
            cand = t
            if suffix and suffix.lower() not in t.lower():
                base = t[: max(10, 60 - len(suffix) - 3)].rstrip(" -–—|")
                cand = f"{base} | {suffix}"
            n = 2
            while cand in used or len(cand) > 60:
                cand = f"{H.unescape(t)[:20].rstrip()} | {suffix or lang} {n}"
                n += 1
            used.add(cand)
            if cand != t:
                h = f.read_text(errors="ignore")
                h = re.sub(r"<title>.*?</title>", f"<title>{esc(cand)}</title>", h, count=1, flags=re.S | re.I)
                f.write_text(h)

    # 1c) 同文异 URL：非 self-canonical 的页面加 noindex，并把内链改到规范 URL
    dup_map = {}
    for f in DIST.rglob("*.html"):
        if "/theme/" in f.as_posix():
            continue
        h = f.read_text(errors="ignore")
        if re.search(r'http-equiv=["\']?refresh', h, re.I):
            continue
        cm = re.search(r'<link\s+rel="canonical"\s+href="([^"]+)"', h, re.I)
        if not cm:
            continue
        url = url_of(f)
        canon = unquote(cm.group(1))
        if canon.startswith(SITE):
            cpath = canon[len(SITE):] or "/"
        else:
            continue
        if cpath.rstrip("/") != url.rstrip("/"):
            dup_map[url] = cpath

    dedup_noindex = 0
    for f in DIST.rglob("*.html"):
        if "/theme/" in f.as_posix():
            continue
        url = url_of(f)
        if url not in dup_map:
            continue
        h = f.read_text(errors="ignore")
        if re.search(r'<meta\s+name="robots"\s+content="[^"]*noindex', h, re.I):
            continue
        h = re.sub(r'<meta\s+name="robots"\s+content="[^"]*"\s*/?>',
                   '<meta name="robots" content="noindex, follow">', h, count=1, flags=re.I)
        f.write_text(h)
        dedup_noindex += 1

    # 内链改写到规范 URL（只改页面里的 <a href>，不动 canonical/hreflang）
    def rewrite_href(m):
        pre, href, post = m.group(1), m.group(2), m.group(3)
        if href.startswith(("mailto:", "tel:", "#", "javascript:", "data:")):
            return m.group(0)
        p = urlparse(H.unescape(href))
        if p.netloc and "frenchfriespro.com" not in p.netloc:
            return m.group(0)
        path = unquote(p.path or "/")
        if not path.startswith("/"):
            path = "/" + path
        if not path.endswith("/") and not re.search(r"\.[a-z0-9]{2,5}$", path, re.I):
            path += "/"
        target = dup_map.get(path)
        if not target:
            return m.group(0)
        frag = f"#{p.fragment}" if p.fragment else ""
        return f"{pre}{quote(target)}{frag}{post}"

    links_rewritten = 0
    for f in DIST.rglob("*.html"):
        if "/theme/" in f.as_posix():
            continue
        h = f.read_text(errors="ignore")
        new = re.sub(r'(<a\b[^>]*\bhref=")([^"]+)(")', rewrite_href, h)
        if new != h:
            f.write_text(new)
            links_rewritten += 1

    # 1d) hreflang 去重：同时存在 en 与 en-US 等短码时，删掉短码
    hreflang_removed = 0
    for f in DIST.rglob("*.html"):
        if "/theme/" in f.as_posix():
            continue
        h = f.read_text(errors="ignore")
        tags = re.findall(r'<link[^>]+rel="alternate"[^>]+hreflang="([^"]+)"[^>]*>', h, re.I)
        if not tags:
            continue
        pairs = {"en": "en-US", "zh": "zh-TW", "es": "es-ES", "de": "de-DE", "fr": "fr-FR",
                 "pt": "pt-BR", "ru": "ru-RU", "ko": "ko-KR"}
        drop = [short for short, long in pairs.items() if short in tags and long in tags]
        if not drop:
            continue
        for short in drop:
            h, n = re.subn(r'<link[^>]+rel="alternate"[^>]+hreflang="' + short + r'"[^>]*>\s*', "", h, flags=re.I)
            hreflang_removed += n
        f.write_text(h)

    # 1e) 描述去重：同一描述出现在多页时，用页面标题作前缀并重新收敛长度
    desc_groups = {}
    for f in DIST.rglob("*.html"):
        if "/theme/" in f.as_posix():
            continue
        h = f.read_text(errors="ignore")
        rm = re.search(r'<meta\s+name="robots"\s+content="([^"]*)"', h, re.I)
        if rm and "noindex" in rm.group(1).lower():
            continue
        dm = re.search(r'<meta\s+name="description"\s+content="(.*?)"\s*/?>', h, re.S | re.I)
        if dm:
            desc_groups.setdefault(H.unescape(dm.group(1)), []).append(f)
    desc_fixed = 0
    for desc, files in desc_groups.items():
        if len(files) < 2:
            continue
        for f in files:
            h = f.read_text(errors="ignore")
            lang = lang_of(url_of(f))
            tm = re.search(r"<title>(.*?)</title>", h, re.S | re.I)
            title = H.unescape(tm.group(1)) if tm else ""
            if title and desc.lower().startswith(title.lower()):
                curated = desc
            else:
                curated = clamp_desc((title + ". " + desc).strip(), lang)
            if curated == desc:
                curated = clamp_desc((title + ". Dinweys frozen french fries. " + desc).strip(), lang)
            h = re.sub(r'<meta\s+name="description"\s+content="[^"]*"\s*/?>',
                       f'<meta name="description" content="{esc(curated)}">', h, count=1, flags=re.I)
            f.write_text(h)
            desc_fixed += 1

    # 1e2) 描述边界兜底：极少数页面差几个字/词，补一句品牌短句后收敛
    PAD = {
        "en": " Dinweys bulk supply.",
        "fr": " Dinweys en gros.",
        "es": " Dinweys al por mayor.",
        "de": " Dinweys Großhandel.",
        "pt": " Dinweys no atacado.",
        "ru": " Dinweys оптом.",
        "ar": " Dinweys بالجملة.",
        "ko": " Dinweys 대량 공급.",
        "ja": " Dinweys 一括供給。",
        "zh": " Dinweys 批量供应。",
    }
    desc_padded = 0
    for f in DIST.rglob("*.html"):
        if "/theme/" in f.as_posix():
            continue
        h = f.read_text(errors="ignore")
        rm = re.search(r'<meta\s+name="robots"\s+content="([^"]*)"', h, re.I)
        if rm and "noindex" in rm.group(1).lower():
            continue
        dm = re.search(r'<meta\s+name="description"\s+content="(.*?)"\s*/?>', h, re.S | re.I)
        if not dm:
            continue
        desc = H.unescape(dm.group(1))
        lang = lang_of(url_of(f))
        if lang in CJK_LANGS:
            n = len(CJK_RE.findall(desc))
            if 40 <= n <= 90:
                continue
            new = desc + PAD.get(lang, "")
            new = clamp_desc(new, lang) if len(CJK_RE.findall(new)) > 90 else new
        elif lang in ("ru", "ar"):
            n = len(WORD_RE.findall(desc))
            if 18 <= n <= 28:
                continue
            new = desc + PAD.get(lang, "")
            if len(WORD_RE.findall(new)) > 28:
                new = " ".join(WORD_RE.findall(new)[:28])
        else:
            if 140 <= len(desc) <= 155:
                continue
            new = desc + PAD.get(lang, "")
            if len(new) > 155:
                new = new[:155].rsplit(" ", 1)[0]
        if new != desc:
            h = re.sub(r'<meta\s+name="description"\s+content="[^"]*"\s*/?>',
                       f'<meta name="description" content="{esc(new)}">', h, count=1, flags=re.I)
            f.write_text(h)
            desc_padded += 1

    # 1e3) 跨语言/同语言重复描述：追加语言或 slug 标识，确保唯一
    LANG_TAG = {
        "en": "English edition.", "fr": "Édition française.", "es": "Edición en español.",
        "de": "Deutsche Ausgabe.", "pt": "Edição em português.", "ru": "Русское издание.",
        "ar": "النسخة العربية.", "zh": "中文版。", "ja": "日本語版。", "ko": "한국어판.",
    }
    groups2 = {}
    for f in DIST.rglob("*.html"):
        if "/theme/" in f.as_posix():
            continue
        h = f.read_text(errors="ignore")
        rm = re.search(r'<meta\s+name="robots"\s+content="([^"]*)"', h, re.I)
        if rm and "noindex" in rm.group(1).lower():
            continue
        dm = re.search(r'<meta\s+name="description"\s+content="(.*?)"\s*/?>', h, re.S | re.I)
        if dm:
            groups2.setdefault(H.unescape(dm.group(1)), []).append(f)
    desc_retagged = 0
    for desc, files in groups2.items():
        if len(files) < 2:
            continue
        langs = {lang_of(url_of(f)) for f in files}
        for f in files:
            h = f.read_text(errors="ignore")
            lang = lang_of(url_of(f))
            if len(langs) > 1:
                tag = LANG_TAG.get(lang, lang)
            else:
                seg = [s for s in unquote(url_of(f)).split("/") if s]
                tag = re.sub(r"[-_]+", " ", seg[-1])[:20] if seg else lang
            new = clamp_desc((desc + " " + tag).strip(), lang)
            if new == desc:
                new = clamp_desc((tag + " " + desc).strip(), lang)
            h = re.sub(r'<meta\s+name="description"\s+content="[^"]*"\s*/?>',
                       f'<meta name="description" content="{esc(new)}">', h, count=1, flags=re.I)
            f.write_text(h)
            desc_retagged += 1

    # 1f) hreflang x-default：指向英文版本
    xdefault = 0
    for f in DIST.rglob("*.html"):
        if "/theme/" in f.as_posix():
            continue
        h = f.read_text(errors="ignore")
        if 'hreflang="x-default"' in h:
            continue
        m = re.search(r'<link[^>]+hreflang="(?:en-US|en)"[^>]+href="([^"]+)"[^>]*>', h, re.I)
        if not m:
            continue
        h = h.replace(m.group(0), m.group(0) + f'\n<link rel="alternate" hreflang="x-default" href="{m.group(1)}" />', 1)
        f.write_text(h)
        xdefault += 1

    # 1c2) 归档/标签/作者/embed 页统一 noindex（薄页，不进索引）
    ARCHIVE_HINTS = ("/product-tag/", "/tag/", "/author/", "/embed/", "/제품+태그/", "/тег/",
                     "/etiqueta/", "/étiquette/", "/produkt-tag/", "/タグ/", "/태그/", "/علامة",
                     "/brand/", "/品牌/", "/marca/", "/marque/", "/marke/", "/бренд/", "/merk/", "/브랜드/")
    archive_noindex = 0
    for f in DIST.rglob("*.html"):
        if "/theme/" in f.as_posix():
            continue
        url = unquote(url_of(f))
        if not any(h in url for h in ARCHIVE_HINTS):
            continue
        h = f.read_text(errors="ignore")
        if re.search(r'<meta\s+name="robots"\s+content="[^"]*noindex', h, re.I):
            continue
        if re.search(r'<meta\s+name="robots"', h, re.I):
            h = re.sub(r'<meta\s+name="robots"\s+content="[^"]*"\s*/?>',
                       '<meta name="robots" content="noindex, follow">', h, count=1, flags=re.I)
        else:
            h = h.replace("</head>", '<meta name="robots" content="noindex, follow">\n</head>', 1)
        f.write_text(h)
        archive_noindex += 1

    # 1c3) FAQPage 结构化数据：从页面上已有的问句标题自动抽取（答案 ≥110 字符）
    faq_added = 0
    for f in DIST.rglob("*.html"):
        if "/theme/" in f.as_posix():
            continue
        h = f.read_text(errors="ignore")
        if "FAQPage" in h:
            continue
        rm = re.search(r'<meta\s+name="robots"\s+content="([^"]*)"', h, re.I)
        if rm and "noindex" in rm.group(1).lower():
            continue
        blocks = re.split(r"(?=<h[23]\b)", h, flags=re.I)
        pairs = []
        for blk in blocks:
            hm = re.match(r"<h[23]\b[^>]*>(.*?)</h[23]>(.*)", blk, re.S | re.I)
            if not hm:
                continue
            q = clean_text(hm.group(1)).strip()
            if not q.endswith("?") or not (8 <= len(q) <= 160):
                continue
            a = clean_text(re.split(r"<h[23]\b", hm.group(2), flags=re.I)[0]).strip()
            if len(a) < 110:
                continue
            pairs.append({"@type": "Question", "name": q,
                          "acceptedAnswer": {"@type": "Answer", "text": a[:600]}})
        if len(pairs) < 2:
            continue
        ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": pairs},
                        ensure_ascii=False)
        h = h.replace("</head>", f'<script type="application/ld+json">{ld}</script>\n</head>', 1)
        f.write_text(h)
        faq_added += 1

    # 6) sitemap 重建
    entries = []
    for f in DIST.rglob("*.html"):
        if "/theme/" in f.as_posix():
            continue
        raw = f.read_text(errors="ignore")
        if re.search(r'http-equiv=["\']?refresh', raw, re.I):
            continue
        rm = re.search(r'<meta\s+name="robots"\s+content="([^"]*)"', raw, re.I)
        if rm and "noindex" in rm.group(1).lower():
            continue
        cm = re.search(r'<link\s+rel="canonical"\s+href="([^"]+)"', raw, re.I)
        if not cm:
            continue
        url = url_of(f)
        canon = unquote(cm.group(1)).rstrip("/")
        if canon != (SITE + url).rstrip("/"):
            continue
        entries.append(f"{SITE}{quote(unquote(url))}")

    entries = sorted(set(entries))
    body = "\n".join(f"  <url><loc>{u}</loc></url>" for u in entries)
    (DIST / "sitemap-0.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + "\n</urlset>\n"
    )
    idx = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"<sitemap><loc>{SITE}/sitemap-0.xml</loc></sitemap></sitemapindex>\n"
    )
    (DIST / "sitemap-index.xml").write_text(idx)
    (DIST / "sitemap_index.xml").write_text(idx)

    # 7) llms.txt
    groups = {}
    for u in entries:
        path = unquote(urlparse(u).path)
        lang = lang_of(path)
        groups.setdefault(lang, []).append((path, u))
    lines = ["# frenchfriespro.com", "> Dinweys frozen french fries factory (Hebei, China) — B2B bulk supplier.",
             "> English pages plus 9 translated language roots.", ""]
    for lang in sorted(groups, key=lambda x: (x != "en", x)):
        lines.append(f"## {lang}")
        for path, u in sorted(groups[lang]):
            lines.append(f"- {u}")
        lines.append("")
    (DIST / "llms.txt").write_text("\n".join(lines))

    # 8) markdown 侧车
    side = 0
    for f in DIST.rglob("index.html"):
        if "/theme/" in f.as_posix():
            continue
        raw = f.read_text(errors="ignore")
        if re.search(r'http-equiv=["\']?refresh', raw, re.I):
            continue
        rm = re.search(r'<meta\s+name="robots"\s+content="([^"]*)"', raw, re.I)
        if rm and "noindex" in rm.group(1).lower():
            continue
        cm = re.search(r'<link\s+rel="canonical"\s+href="([^"]+)"', raw, re.I)
        if not cm:
            continue
        url = url_of(f)
        if unquote(cm.group(1)).rstrip("/") != (SITE + url).rstrip("/"):
            continue
        tm = re.search(r"<title>(.*?)</title>", raw, re.S | re.I)
        dm = re.search(r'<meta\s+name="description"\s+content="(.*?)"\s*/?>', raw, re.S | re.I)
        title = H.unescape(tm.group(1)).strip() if tm else url
        desc = H.unescape(dm.group(1)).strip() if dm else ""
        text = main_text(raw)
        md = f"# {title}\n\n{desc}\n\n{text}\n"
        (f.parent / "index.md").write_text(md)
        side += 1

    # 9) _redirects（Cloudflare Pages 等平台可直接生效的 301）
    red_lines = [f"{u} {c} 301" for u, c in sorted(dup_map.items())]
    (DIST / "_redirects").write_text("\n".join(red_lines) + "\n")

    print(f"titles {fixed_title} | desc {fixed_desc} | h1 {fixed_h1} | alt {fixed_alt} | robots {fixed_robots}")
    print(f"duplicates noindex {dedup_noindex} | archive noindex {archive_noindex} | faq +{faq_added} | redirects {len(red_lines)}")
    print(f"links rewritten {links_rewritten} | hreflang removed {hreflang_removed}")
    print(f"desc deduped {desc_fixed} | padded {desc_padded} | retagged {desc_retagged} | x-default added {xdefault}")
    print(f"sitemap urls {len(entries)} | sidecars {side} | llms.txt written")


if __name__ == "__main__":
    main()
