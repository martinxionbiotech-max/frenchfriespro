#!/usr/bin/env python3
"""审计补充明细：标题/描述/H1/重复簇/hreflang/alt。"""
import re, sys, json
from pathlib import Path
from collections import Counter, defaultdict
from html.parser import HTMLParser
from urllib.parse import unquote, urlparse

DIST = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")

class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""; self._t = False
        self.meta = {}; self.h1 = 0; self.lang = ""; self.hreflang = 0
        self.canon = ""; self.imgs = 0; self.noalt = 0
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html": self.lang = a.get("lang","")
        elif tag == "title": self._t = True
        elif tag == "meta":
            if a.get("name"): self.meta[a["name"].lower()] = a.get("content","")
        elif tag == "link":
            if a.get("rel") == "canonical": self.canon = a.get("href","")
            if a.get("rel") == "alternate" and a.get("hreflang"): self.hreflang += 1
        elif tag == "h1": self.h1 += 1
        elif tag == "img":
            self.imgs += 1
            if not a.get("alt"): self.noalt += 1
    def handle_endtag(self, tag):
        if tag == "title": self._t = False
    def handle_data(self, d):
        if self._t: self.title += d

rows = {}
for f in DIST.rglob("*.html"):
    rel = "/" + f.relative_to(DIST).as_posix()
    if rel.endswith("/index.html"): rel = rel[:-10]
    raw = f.read_text(errors="ignore")
    if re.search(r'http-equiv=["\']?refresh', raw, re.I): continue
    p = P(); p.feed(raw)
    seg = [s for s in rel.split("/") if s]
    lang = seg[0] if seg and seg[0] in {"ar","de","es","fr","ja","ko","pt","ru","zh"} else "en"
    rows[rel] = dict(lang=lang, title=p.title.strip(), desc=p.meta.get("description",""),
                     h1=p.h1, noindex="noindex" in (p.meta.get("robots") or "").lower(),
                     canon=p.canon, hreflang=p.hreflang, imgs=p.imgs, noalt=p.noalt)

idx = {u:r for u,r in rows.items() if not r["noindex"]}
print("indexable", len(idx), "| with hreflang:", sum(1 for r in idx.values() if r["hreflang"]>0))
print("canonical != self:", sum(1 for u,r in idx.items() if r["canon"] and r["canon"].rstrip("/") != ("https://frenchfriespro.com"+u).rstrip("/")))
print("h1==0:", sum(1 for r in idx.values() if r["h1"]==0), "h1>1:", sum(1 for r in idx.values() if r["h1"]>1))

tl = [len(r["title"]) for r in idx.values()]
print("title len buckets:", {k: sum(1 for x in tl if a<=x<=b) for k,a,b in [("<=30",0,30),("31-60",31,60),("61-80",61,80),(">80",81,999)]})
print("title examples >60:")
for u,r in list(idx.items()):
    if len(r["title"])>60: print(f"  {len(r['title'])}  {u}  {r['title'][:90]}")

dl = [len(r["desc"]) for r in idx.values() if r["desc"]]
print("desc buckets:", {k: sum(1 for x in dl if a<=x<=b) for k,a,b in [("0(empty)",0,0),("1-60",1,60),("61-140",61,140),("140-155",140,155),(">155",156,999)]})
print("desc shortest:", sorted(((len(r["desc"]),u,r["desc"][:60]) for u,r in idx.items() if r["desc"]))[:5])

# 重复标题组
g = defaultdict(list)
for u,r in idx.items():
    if r["title"]: g[(r["lang"], r["title"])].append(u)
dups = sorted(((len(v),k[1],v) for k,v in g.items() if len(v)>1), reverse=True)
print("dup title groups:", len(dups), "max group:", dups[0][0] if dups else 0)
for n,t,v in dups[:5]: print(f"  {n}x {t[:60]} -> {v[:4]}")

# 非 ASCII slug 与英文 slug 的同内容对
def has_cjk(s): return bool(re.search(r"[^\x00-\x7f]", unquote(s)))
print("non-ascii url share:", sum(1 for u in idx if has_cjk(u)), "/", len(idx))
print("alt: pages with missing alt:", sum(1 for r in idx.values() if r["noalt"]>0), "total missing:", sum(r["noalt"] for r in idx.values()))
