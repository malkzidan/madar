#!/usr/bin/env python3
"""Merge fetched items + the Arabic edition -> data/site.json (+ data/site.js for file:// use)."""
import json, os, re, html
from datetime import datetime

cur = json.load(open("data/curated.json"))
p1 = json.load(open("data/ar_part1.json"))
p2 = json.load(open("data/ar_part2.json"))
import ar_more
import ar_new
from ar_reading import AR_READING
AR = {**p1, **ar_more.AR, **p2["ar"], **ar_new.AR_NEW}
CACHE = json.load(open("data/ar_cache.json")) if os.path.exists("data/ar_cache.json") else {"items": {}, "pages": {}}
AR = {**AR, **{k: tuple(v) for k, v in CACHE.get("items", {}).items()}}
BOOKS = p2["books"]

JUNK = {"general science", "machine intelligence", "a blog post by liquid ai on hugging face",
        "we’re on a journey to advance and democratize artificial intelligence through open source and open science."}

FURNITURE = [
    r"^\s*\[[^\]]{1,24}\]\s*",                      # [AINews] style feed tags
    r"\s*(?:Continue reading|Read more|Read the full post|Subscribe(?: now)?)\b.*$",
    r"\s*The post .{0,120} appeared first on .{0,80}\.?$",
    r"\s*\|\s*(?:Hugging Face|Substack|Medium|YouTube)\s*$",
    r"\s*https?://\S+\s*$",
]

def clean_title(s):
    t = (s or "").strip()
    for pat in FURNITURE:
        t = re.sub(pat, "", t, flags=re.I | re.S)
    return re.sub(r"\s+", " ", t).strip()

SENT_END = re.compile(r"[.!?\u061f][\"\'\u201d\u2019)\]]?(?:\s|$)")

def prose(s, maxlen=420):
    """Make feed text read as prose: no markdown, no bare URLs, no code ticks,
    no math delimiters, no feed-made ellipsis left hanging on half a word."""
    s = (s or "").strip()
    if not s:
        return ""
    s = re.sub(r"\[([^\]]{1,120})\]\((?:[^()]|\([^()]*\))*\)", r"\1", s)  # [text](url) -> text
    s = re.sub(r"`{1,3}([^`]*)`{1,3}", r"\1", s)                              # `code` -> code
    s = re.sub(r"<[^>]{1,200}>", " ", s)                                       # stray tags
    s = s.replace("&amp;", "&").replace("&quot;", '"').replace("&#39;", "'")
    s = s.replace("&nbsp;", " ").replace("&lt;", "<").replace("&gt;", ">")
    s = re.sub(r"https?://\S+", "", s)                                         # bare urls
    s = re.sub(r"\s+", " ", s).strip()
    # a sentence carrying a bare $$ reads as data, not prose: keep only what comes before it
    if "$$" in s:
        cut = s.find("$$")
        before = s[:cut]
        ends = list(SENT_END.finditer(before))
        s = before[:ends[-1].end()].strip() if ends else before.strip()
    # feed ellipsis: drop it, then drop the half word / half sentence it was hiding
    if re.search(r"(\.{3,}|\u2026)\s*$", s):
        s = re.sub(r"(\.{3,}|\u2026)\s*$", "", s).strip()
        ends = list(SENT_END.finditer(s))
        if ends and ends[-1].end() > len(s) * 0.45:
            s = s[:ends[-1].end()].strip()
        else:  # no clean sentence end: cut back to the last whole word
            s = re.sub(r"\s+\S{0,12}$", "", s).strip() if not SENT_END.search(s[-3:]) else s
    s = re.sub(r"\s+([,.;:!?\u060c\u061b\u061f])", r"\1", s)
    s = re.sub(r"\(\s+", "(", s)
    s = re.sub(r"\s+\)", ")", s)
    s = s.strip(" -–—|,;:")
    if len(s) > maxlen:
        cut = s[:maxlen]
        ends = [m for m in SENT_END.finditer(cut) if m.end() > maxlen * 0.5]
        if ends:  # a whole sentence is better than a cut with an ellipsis
            s = cut[:ends[-1].end()].rstrip()
        else:
            s = cut[:cut.rfind(" ")].rstrip(" ,;:") + "\u2026"
    return s

def clean_en(s, title="", maxlen=300):
    s = (s or "").strip()
    if title:
        t = re.sub(r"\s+", " ", title).strip()
        head = s[:len(t)].lower()
        if len(t) > 15 and head.startswith(t[:40].lower()):
            s = s[len(t):].lstrip(" .:-–—|")
    if len(s) < 55 or s.lower() in JUNK or s.lower().startswith("a blog post by"):
        return ""
    for pat in FURNITURE:
        s = re.sub(pat, "", s, flags=re.I | re.S)
    s = re.sub(r"\s+", " ", s).strip()
    s = prose(s, maxlen)
    return s if len(s) >= 55 else ""

def money(p):
    try: v = float(p)
    except Exception: return "?"
    per_m = v * 1_000_000
    if per_m == 0: return "مجاني"
    if per_m < 0.1: return f"${per_m:.3f}"
    if per_m < 10: return f"${per_m:.2f}".rstrip("0").rstrip(".")
    return f"${per_m:,.0f}"

def ctx(n):
    if not n: return ""
    if n >= 1_000_000: return f"{n/1_000_000:.0f}M"
    return f"{n//1000}K"

ARABIC_SOURCES = {"مكشفي (Mukashfi)"}

def build(section, kind):
    out = []
    for i in cur[section]:
        ar = AR.get(i["id"])
        native = ar is None and i.get("source") in ARABIC_SOURCES
        if native:  # Arabic-native source: the published text is already Arabic
            title_ar, summary_ar = i["title"], i["summary"]
        elif ar is None:  # no translation yet: the card stays English-only
            title_ar, summary_ar = "", ""
        else:
            title_ar, summary_ar = ar
        item = {
            "id": i["id"], "kind": kind, "source": i["source"],
            "url": i["url"], "published": i["published"],
            **({"day": i["day"]} if i.get("day") else {}),
            "title": prose(clean_title(i["title"])), "title_ar": prose(title_ar),
            "summary_ar": prose(summary_ar),
            "summary_en": "" if native else clean_en(i["summary"], i["title"], 340 if kind == "paper" else 300),
            "native_ar": native,
        }
        if kind == "model":
            prov, _, name = (i["title"] or "").partition(": ")
            item["provider"] = prov
            item["model"] = name or i["title"]
            item["title_ar"] = title_ar
            item["meta"] = {"context": ctx(i.get("context_length")),
                            "in": money(i.get("prompt_price")),
                            "out": money(i.get("completion_price"))}
        if kind == "paper":
            item["meta"] = {"upvotes": i.get("upvotes"), "authors": i.get("authors") or ""}
        out.append(item)
    return out

QUOTES = json.load(open("data/quotes.json"))

# The one place the site's name and tagline live.
SITE = {"name": "مَدار", "tagline": "AI, from the source"}

READING = json.load(open("data/reading.json")) if os.path.exists("data/reading.json") else {"books": []}
for b in READING.get("books", []):
    for pg in b["pages"]:
        hit = CACHE.get("pages", {}).get(f"{b['id']}:{pg['n']}")
        hand = AR_READING.get(pg["n"]) if b["id"] == "d2l" else None
        pair = hand or (tuple(hit) if hit else None)
        if pair:
            pg["ar"], pg["why"] = pair[0], pair[1] if len(pair) > 1 else ""

site = {
    "built_at": cur["built_at"],
    "reading": READING["books"],
    "site": SITE,
    "quotes": QUOTES,
    "people": build("people", "people"),
    "news": build("news", "news"),
    "papers": build("papers", "paper"),
    "models": build("models", "model"),
    "books": [{"id": f"book-{n}", "kind": "book", "title": b["title"], "title_ar": b["title_ar"],
               "author": b["author"], "url": b["url"],
               "note_en": b.get("note_en", ""), "who_en": b.get("who_en", ""),
               "note_ar": b["note_ar"], "who_ar": b["who_ar"]}
              for n, b in enumerate(BOOKS, 1)],
}
json.dump(site, open("data/site.json", "w"), ensure_ascii=False, indent=1)
open("data/site.js", "w").write("window.SITE_DATA = " + json.dumps(site, ensure_ascii=False) + ";\n")
print({k: len(v) for k, v in site.items() if isinstance(v, list)})
missing = [i["id"] for s in ("people", "news", "papers", "models") for i in site[s] if not i["title_ar"]]
print("missing arabic:", missing)
print("no english excerpt:", sum(1 for s in ("people", "news", "papers", "models") for i in site[s] if not i["summary_en"] and not i["native_ar"]))
