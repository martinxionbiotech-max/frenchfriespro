#!/usr/bin/env python3
"""全站内容审计（针对 WordPress 静态镜像：百分号编码 slug、多语言、跳转页）。

修正 site-audit.py 在该站上的已知假阳性：
- 内链先 unquote 再解析，避免把存在的日语/阿语页判成断链
- meta-refresh 跳转页算合法目标
- CJK 用字符数，不按空格分词
- 重复度按同语言、正文容器计算
- noindex 归档页单独统计，不混入可索引页
"""
from __future__ import annotations

import json
import re
import sys
import html as htmllib
from collections import Counter, defaultdict, deque
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

DIST = Path(sys.argv[1] if len(sys.argv) > 1 else "dist").resolve()
CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")
WORD_RE = re.compile(r"[^\W\d_]+", re.UNICODE)
LANG_PREFIXES = {"ar", "de", "es", "fr", "ja", "ko", "pt", "ru", "zh"}


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._in_title = False
        self.meta = {}
        self.links = []
        self.h1 = 0
        self.ldjson = []
        self._in_script = False
        self._script_type = ""
        self._script_buf = []
        self._in_main = False
        self._in_skip = 0
        self.text_parts = []
        self.img_no_alt = 0
        self.redirect = None
        self.html_lang = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.html_lang = a.get("lang", "")
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            if a.get("http-equiv", "").lower() == "refresh" and self.redirect is None:
                c = a.get("content", "")
                m = re.search(r"url=(.+)", c, re.I)
                if m:
                    self.redirect = m.group(1).strip().strip("'\"")
            if a.get("name"):
                self.meta[a["name"].lower()] = a.get("content", "")
        elif tag == "link":
            if a.get("rel") == "canonical":
                self.meta["canonical"] = a.get("href", "")
        elif tag == "a":
            self.links.append(a.get("href", ""))
        elif tag == "h1":
            self.h1 += 1
        elif tag == "script":
            self._in_script = True
            self._script_type = a.get("type", "")
            self._script_buf = []
        elif tag in ("main", "article"):
            self._in_main = True
        elif tag in ("header", "footer", "nav"):
            self._in_skip += 1
        elif tag == "img" and not a.get("alt"):
            self.img_no_alt += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag == "script":
            if self._script_type == "application/ld+json":
                self.ldjson.append("".join(self._script_buf))
            self._in_script = False
        elif tag == "main" or tag == "article":
            self._in_main = False
        elif tag in ("header", "footer", "nav") and self._in_skip:
            self._in_skip -= 1

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._in_script:
            self._script_buf.append(data)
            return
        if self._in_skip:
            return
        if self._in_main:
            self.text_parts.append(data)


def norm_url(u: str) -> str | None:
    if not u:
        return None
    u = htmllib.unescape(u.strip())
    if u.startswith(("mailto:", "tel:", "javascript:", "#", "data:")):
        return None
    p = urlparse(u)
    if p.netloc and "frenchfriespro.com" not in p.netloc:
        return None
    path = unquote(p.path or "/")
    if not path.startswith("/"):
        path = "/" + path
    if re.search(r"\.[a-z0-9]{2,5}$", path, re.I) and not path.endswith("/"):
        return path
    if not path.endswith("/"):
        path += "/"
    return path


def load():
    pages = {}
    redirects = {}
    for f in DIST.rglob("*.html"):
        rel = f.relative_to(DIST).as_posix()
        url = "/" + rel
        if url.endswith("/index.html"):
            url = url[: -len("index.html")]
        pages[url] = f
    for url, f in list(pages.items()):
        try:
            raw = f.read_text(errors="ignore")
        except OSError:
            continue
        m = re.search(r'http-equiv=["\']?refresh["\']?[^>]*content=["\']?\s*\d+\s*;\s*url=([^"\'>\s]+)', raw, re.I)
        if m:
            target = norm_url(htmllib.unescape(m.group(1)))
            if target:
                redirects[url] = target
    return pages, redirects


def text_metrics(text: str, lang: str):
    cjk = len(CJK_RE.findall(text))
    words = len(WORD_RE.findall(text))
    return cjk, words


def shingles(text: str, lang: str, k: int = 5):
    if lang in ("zh", "ja", "ko"):
        chars = "".join(CJK_RE.findall(text))
        kk = 6
        return {chars[i : i + kk] for i in range(max(0, len(chars) - kk + 1))}
    toks = WORD_RE.findall(text.lower())
    if len(toks) < 20:
        return set()
    return {" ".join(toks[i : i + k]) for i in range(len(toks) - k + 1)}


def lang_of(url: str, html_lang: str) -> str:
    seg = [s for s in url.split("/") if s]
    if seg and seg[0] in LANG_PREFIXES:
        return seg[0]
    return "en"


def main():
    pages, redirects = load()
    rows = {}
    ld_types = Counter()
    ld_invalid = 0
    for url, f in pages.items():
        p = PageParser()
        try:
            p.feed(f.read_text(errors="ignore"))
        except Exception:
            continue
        if p.redirect:
            continue
        text = " ".join(p.text_parts)
        text = re.sub(r"\s+", " ", text).strip()
        lang = lang_of(url, p.html_lang)
        cjk, words = text_metrics(text, lang)
        robots = (p.meta.get("robots") or "").lower()
        rows[url] = {
            "file": f,
            "title": htmllib.unescape(p.title.strip()),
            "desc": htmllib.unescape(p.meta.get("description", "")),
            "canonical": p.meta.get("canonical", ""),
            "lang": lang,
            "h1": p.h1,
            "noindex": "noindex" in robots,
            "text": text,
            "cjk": cjk,
            "words": words,
            "links": p.links,
            "ld": p.ldjson,
            "img_no_alt": p.img_no_alt,
        }
        for raw in p.ldjson:
            try:
                data = json.loads(raw)
            except Exception:
                ld_invalid += 1
                continue
            stack = [data]
            while stack:
                node = stack.pop()
                if isinstance(node, dict):
                    t = node.get("@type")
                    if isinstance(t, str):
                        ld_types[t] += 1
                    elif isinstance(t, list):
                        ld_types.update(t)
                    stack.extend(node.values())
                elif isinstance(node, list):
                    stack.extend(node)

    # ---- 链接解析 ----
    def resolve(url):
        if url in redirects:
            url = redirects[url]
        if url in pages:
            return url
        if url.rstrip("/") in pages:
            return url.rstrip("/") + "/"
        # 静态资源（图片/CSS/JS/字体）直接查文件
        if re.search(r"\.[a-z0-9]{2,5}$", url, re.I):
            if (DIST / url.lstrip("/")).exists():
                return url
        return None

    inbound = Counter()
    broken = Counter()
    for url, r in rows.items():
        seen = set()
        for href in r["links"]:
            t = norm_url(href)
            if not t or t in seen:
                continue
            seen.add(t)
            resolved = resolve(t)
            if resolved is None:
                broken[t] += 1
            else:
                inbound[resolved] += 1

    indexable = {u for u, r in rows.items() if not r["noindex"]}
    orphans = sorted(u for u in indexable if inbound.get(u, 0) == 0)

    # BFS from home
    depth = {"/": 0}
    q = deque(["/"])
    while q:
        cur = q.popleft()
        if cur not in rows:
            continue
        for href in rows[cur]["links"]:
            t = norm_url(href)
            if not t:
                continue
            r = resolve(t)
            if not r or r in depth or r not in rows:
                continue
            depth[r] = depth[cur] + 1
            q.append(r)

    # ---- 标题/描述 ----
    def desc_ok(desc, lang):
        if lang in ("zh", "ja", "ko"):
            return 40 <= len(CJK_RE.findall(desc)) <= 90
        if lang in ("ru", "ar"):
            return 18 <= len(WORD_RE.findall(desc)) <= 28
        return 140 <= len(desc) <= 155

    idx_rows = {u: r for u, r in rows.items() if not r["noindex"]}
    title_bad = [u for u, r in idx_rows.items() if not (1 <= len(r["title"]) <= 60)]
    desc_empty = [u for u, r in idx_rows.items() if not r["desc"]]
    desc_bad = [u for u, r in idx_rows.items() if r["desc"] and not desc_ok(r["desc"], r["lang"])]
    h1_bad = [u for u, r in idx_rows.items() if r["h1"] != 1]

    def dup_key(field):
        c = defaultdict(list)
        for u, r in idx_rows.items():
            if r[field]:
                c[(r["lang"], r[field])].append(u)
        return {k: v for k, v in c.items() if len(v) > 1}

    dup_titles = dup_key("title")
    dup_desc = dup_key("desc")

    canon_missing = [u for u, r in idx_rows.items() if not r["canonical"]]
    canon_dup = defaultdict(list)
    for u, r in idx_rows.items():
        if r["canonical"]:
            canon_dup[r["canonical"]].append(u)
    canon_dup = {k: v for k, v in canon_dup.items() if len(v) > 1}

    # ---- 重复内容（同语言） ----
    by_lang = defaultdict(list)
    for u, r in idx_rows.items():
        if "/product-tag/" in u or re.search(r"/page/\d+/$", u) or "/author/" in u:
            continue
        if r["words"] + r["cjk"] < 120:
            continue
        by_lang[r["lang"]].append((u, shingles(r["text"], r["lang"])))

    pairs = []
    for lang, items in by_lang.items():
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, sa = items[i]
                b, sb = items[j]
                if not sa or not sb:
                    continue
                inter = len(sa & sb)
                union = len(sa | sb)
                if union:
                    jac = inter / union
                    if jac > 0.12:
                        pairs.append((round(jac, 3), a, b))
    pairs.sort(reverse=True)
    same_1 = [p for p in pairs if p[0] >= 0.98]

    # ---- 深度 ----
    def depth_stat(lang):
        vals = [(r["cjk"] if lang in ("zh", "ja", "ko") else r["words"]) for u, r in idx_rows.items() if r["lang"] == lang]
        vals.sort()
        if not vals:
            return None
        n = len(vals)
        return n, vals[n // 2], vals[0], vals[-1]

    # ---- 外链 ----
    ext = Counter()
    for r in idx_rows.values():
        for href in r["links"]:
            h = urlparse(htmllib.unescape(href))
            if h.netloc and "frenchfriespro.com" not in h.netloc:
                ext[h.netloc] += 1

    # ---- 输出 ----
    print(f"html files: {len(pages)}  content pages: {len(rows)}  redirect pages: {len(redirects)}")
    print(f"indexable: {len(indexable)}  noindex: {len(rows)-len(indexable)}")
    print(f"broken internal links: {len(broken)}  (top: {list(broken.items())[:5]})")
    print(f"orphans(indexable): {len(orphans)}  unreachable: {len([u for u in indexable if u not in depth])}")
    print(f"click depth: {Counter(depth.values())}")
    print()
    print(f"titles out of range: {len(title_bad)} / {len(idx_rows)}")
    print(f"dup titles: {sum(len(v) for v in dup_titles.values())} pages in {len(dup_titles)} groups")
    print(f"desc empty: {len(desc_empty)}  desc out of rule: {len(desc_bad)}")
    print(f"dup desc: {sum(len(v) for v in dup_desc.values())} pages in {len(dup_desc)} groups")
    print(f"h1 != 1: {len(h1_bad)}  canonical missing: {len(canon_missing)}  canonical dup: {len(canon_dup)}")
    print()
    for lang in ["en", "ar", "de", "es", "fr", "ja", "ko", "pt", "ru", "zh"]:
        s = depth_stat(lang)
        if s:
            print(f"depth {lang}: n={s[0]} median={s[1]} min={s[2]} max={s[3]}")
    print()
    print(f"near-dup pairs >0.12: {len(pairs)}  >=0.98 (same content): {len(same_1)}")
    for p in pairs[:10]:
        print("  ", p)
    print()
    print(f"JSON-LD scripts: {sum(len(r['ld']) for r in rows.values())} invalid: {ld_invalid}")
    print("LD types:", ld_types.most_common(10))
    print(f"pages with FAQPage: {sum(1 for r in rows.values() if any('FAQPage' in s for s in r['ld']))}")
    print(f"img without alt: {sum(r['img_no_alt'] for r in rows.values())} across {sum(1 for r in rows.values() if r['img_no_alt'])} pages")
    print(f"external links: {sum(ext.values())} -> {len(ext)} domains {ext.most_common(5)}")
    print(f"llms.txt: {(DIST/'llms.txt').exists()}  sidecars: {len(list(DIST.rglob('*.md')))}")
    print(f"noindex langs: {Counter(lang_of(u, rows[u]['lang']) for u in rows if rows[u]['noindex'])}")


if __name__ == "__main__":
    main()
