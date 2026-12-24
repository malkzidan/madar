#!/usr/bin/env python3
"""Build the reading companion's pages: one real section of the book per page.

Only books whose licence allows us to store a section and translate it go here.
Dive into Deep Learning is CC BY-SA 4.0, so a section can be shown with its
source link on every page. The shelf keeps the other books; they are read on
their own site, not here.
"""
import json
import re
import html
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (compatible; MadarBot/1.0)"}
BASE = "https://d2l.ai/"


def get(u):
    req = urllib.request.Request(u, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as f:
        return f.read().decode("utf-8", "ignore")


def math_clean(t):
    """LaTeX in the middle of a sentence reads as noise. Turn the common pieces
    into the symbols they stand for, and drop the rest."""
    t = t.replace("\\(", "").replace("\\)", "").replace("\\[", "").replace("\\]", "")
    t = t.replace("\\left", "").replace("\\right", "").replace("\\,", " ").replace("\\;", " ")
    t = re.sub(r"\\mathbf\{([^{}]*)\}", r"\1", t)
    t = re.sub(r"\\mathrm\{([^{}]*)\}", r"\1", t)
    t = re.sub(r"\\text\{([^{}]*)\}", r"\1", t)
    t = t.replace("\\infty", "∞").replace("\\top", "ᵀ").replace("\\nabla", "∇").replace("\\cdot", "·")
    t = t.replace("\\times", "×").replace("\\sum", "Σ").replace("\\in", " in ")
    t = re.sub(r"\\[a-zA-Z]+", "", t)
    t = t.replace("{,}", ",").replace("\\{", "{").replace("\\}", "}")
    t = re.sub(r"[{}]", "", t)
    t = re.sub(r"\s+([,.;:])", r"\1", t)
    return re.sub(r"\s+", " ", t).strip()


def clean(h):
    h = re.sub(r"(?is)<(script|style|nav|footer|table)[^>]*>.*?</\1>", " ", h)
    h = re.sub(r"(?is)<span class=\"math[^\"]*\"[^>]*>(.*?)</span>", r"\1", h)
    t = html.unescape(re.sub(r"<[^>]+>", " ", h))
    return math_clean(re.sub(r"\s+", " ", t).strip())


def section(url):
    page = get(url)
    m = re.search(r"(?is)<h1[^>]*>(.*?)</h1>", page)
    head = clean(m.group(1)) if m else ""
    body = page
    if m:
        body = page[m.end():]
    paras = re.findall(r"(?is)<p[^>]*>(.*?)</p>", body)
    text = ""
    for p in paras:
        c = clean(p)
        if len(c) < 60:
            continue
        if re.match(r"(?i)(this section|in this section|we will|table of contents|discuss)", c) and len(text) == 0:
            pass
        text += (" " if text else "") + c
        if len(text) > 700:
            break
    # keep whole sentences
    if len(text) > 480:
        cut = text[:480]
        ends = [x.end() for x in re.finditer(r"[.!?](?:\s|$)", cut)]
        text = cut[:ends[-1]].strip() if ends else cut.strip() + "…"
    return head, text


TOC = get(BASE)
links = []
for l in re.findall(r'href="(\./chapter_[^"#]+)"', TOC):
    if l not in links:
        links.append(l)
SKIP = ("chapter_preface", "chapter_installation", "chapter_notation")
wanted = [l for l in links if not l[2:].startswith(SKIP)]

pages, n = [], 0
for rel in wanted:
    if n >= 30:
        break
    url = BASE + rel[2:]
    try:
        head, text = section(url)
    except Exception as e:
        print("skip", rel, e)
        continue
    if not head or len(text) < 160:
        continue
    n += 1
    pages.append({"n": n, "head": head, "en": text, "url": url})

book = {
    "id": "d2l",
    "title": "Dive into Deep Learning",
    "authors": "Aston Zhang, Zachary Lipton, Mu Li, Alex Smola",
    "url": BASE,
    "licence": "CC BY-SA 4.0",
    "pages": pages,
}
json.dump({"books": [book]}, open("data/reading.json", "w"), ensure_ascii=False, indent=1)
print("reading.json", len(pages), "pages")
for p in pages[:3]:
    print(p["n"], p["head"], "|", p["en"][:90])
