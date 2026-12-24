#!/usr/bin/env python3
"""Fetch AI news, people posts, papers and models from original sources -> data/raw/*.json"""
import json, re, sys, time, urllib.request, html
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import xml.etree.ElementTree as ET

UA = {"User-Agent": "Mozilla/5.0 (compatible; MalakAINews/1.0; +https://example.local)"}

class Redirect308(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, newurl)

_opener = urllib.request.build_opener(Redirect308)

def get(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with _opener.open(req, timeout=timeout) as r:
        return r.read()

def strip_tags(s):
    if not s: return ""
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def clip(s, n=320):
    s = s.strip()
    if len(s) <= n: return s
    cut = s[:n].rsplit(" ", 1)[0]
    return cut.rstrip(",.;: ") + "…"

def parse_date(v):
    if not v: return None
    v = v.strip()
    try:
        dt = parsedate_to_datetime(v)
        if dt.tzinfo is None: dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except Exception:
        pass
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(v.replace("Z", "+0000") if fmt.endswith("%z") else v, fmt)
            if dt.tzinfo is None: dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc).isoformat()
        except Exception:
            continue
    return None

NS = {"a": "http://www.w3.org/2005/Atom", "dc": "http://purl.org/dc/elements/1.1/",
      "content": "http://purl.org/rss/1.0/modules/content/", "media": "http://search.yahoo.com/mrss/"}

def parse_feed(xml_bytes):
    root = ET.fromstring(xml_bytes)
    items = []
    tag = root.tag.split("}")[-1]
    if tag == "feed":  # atom
        for e in root.findall("a:entry", NS):
            def t(p):
                el = e.find(p, NS)
                return (el.text or "").strip() if el is not None and el.text else ""
            link = ""
            for le in e.findall("a:link", NS):
                if le.get("rel") in (None, "alternate"):
                    link = le.get("href") or ""
                    break
            summary = t("a:summary") or t("a:content")
            author = ""
            ae = e.find("a:author/a:name", NS)
            if ae is not None and ae.text: author = ae.text.strip()
            items.append({
                "title": strip_tags(t("a:title")),
                "url": link,
                "published": parse_date(t("a:published") or t("a:updated")),
                "summary": clip(strip_tags(summary)),
                "author": author,
            })
    else:  # rss
        for e in root.findall("./channel/item") or root.findall(".//item"):
            def t(p):
                el = e.find(p)
                return (el.text or "").strip() if el is not None and el.text else ""
            desc = t("description") or t("{%s}encoded" % NS["content"])
            items.append({
                "title": strip_tags(t("title")),
                "url": t("link"),
                "published": parse_date(t("pubDate") or t("{%s}date" % NS["dc"])),
                "summary": clip(strip_tags(desc)),
                "author": t("{%s}creator" % NS["dc"]) or t("author"),
            })
    return items

NEWS = [
    ("OpenAI", "https://openai.com/news/rss.xml"),
    ("Google", "https://blog.google/technology/ai/rss/"),
    ("The Verge", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),
    ("Hugging Face", "https://huggingface.co/blog/feed.xml"),
    ("Google Research", "https://research.google/blog/rss/"),
    ("Google DeepMind", "https://deepmind.google/blog/rss.xml"),
    ("Microsoft Research", "https://www.microsoft.com/en-us/research/feed/"),
    ("MIT News", "https://news.mit.edu/rss/topic/artificial-intelligence2"),
    ("TechCrunch", "https://techcrunch.com/category/artificial-intelligence/feed/"),
    ("MIT Technology Review", "https://www.technologyreview.com/topic/artificial-intelligence/feed"),
    ("The Decoder", "https://the-decoder.com/feed/"),
    ("Wired", "https://www.wired.com/feed/tag/ai/latest/rss"),
    ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/index"),
    ("404 Media", "https://www.404media.co/rss/"),
    ("Rest of World", "https://restofworld.org/feed/latest/"),
    ("The Guardian", "https://www.theguardian.com/technology/rss"),
    ("BBC News", "https://feeds.bbci.co.uk/news/technology/rss.xml"),
    ("Engadget", "https://www.engadget.com/rss.xml"),
    ("CNBC", "https://www.cnbc.com/id/19854910/device/rss/rss.html"),
    ("SiliconANGLE", "https://siliconangle.com/feed/"),
    ("The Register", "https://www.theregister.com/headlines.atom"),
]
PEOPLE = [
    ("Simon Willison", "https://simonwillison.net/atom/everything/"),
    ("Latent Space", "https://www.latent.space/feed"),
    ("Sebastian Raschka", "https://magazine.sebastianraschka.com/feed"),
    ("Interconnects (Nathan Lambert)", "https://www.interconnects.ai/feed"),
    ("Import AI (Jack Clark)", "https://importai.substack.com/feed"),
    ("Ethan Mollick", "https://www.oneusefulthing.org/feed"),
    ("Hamel Husain", "https://hamel.dev/index.xml"),
    ("مكشفي (Mukashfi)", "https://mukashfi.substack.com/feed"),
]

out = {"fetched_at": datetime.now(timezone.utc).isoformat(), "news": [], "people": [], "errors": []}

for group, sources in (("news", NEWS), ("people", PEOPLE)):
    for name, url in sources:
        try:
            items = parse_feed(get(url))
            items = [i for i in items if i.get("title")]
            for i in items:
                i["source"] = name
                i["source_url"] = url
            out[group].extend(items)
            print(f"{group:7s} {name:32s} {len(items):3d} items  newest={max([i['published'] or '' for i in items], default='-')}")
        except Exception as e:
            out["errors"].append({"source": name, "url": url, "error": repr(e)})
            print(f"{group:7s} {name:32s} FAILED {e!r}", file=sys.stderr)

# Hacker News: backfills days the news feeds no longer reach, and surfaces the
# messy stories (incidents, lawsuits, model misbehaviour) that the desks skip.
def fetch_hn():
    import time as _t
    since = int(_t.time()) - 9 * 86400
    seen, items = set(), []
    for q in ("AI", "LLM", "model", "robot"):
        u = (f"https://hn.algolia.com/api/v1/search?query={q}&tags=story"
             f"&numericFilters=created_at_i>{since},points>80&hitsPerPage=150")
        d = json.loads(get(u))
        for h in d.get("hits", []):
            t = (h.get("title") or "").strip()
            link = h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID')}"
            if not t or link in seen:
                continue
            if t.lower().startswith(("show hn", "ask hn", "tell hn")):
                continue
            seen.add(link)
            items.append({"title": t, "url": link, "published": h.get("created_at"),
                          "summary": "", "author": "", "source": "Hacker News",
                          "source_url": "https://news.ycombinator.com/",
                          "points": h.get("points")})
    return items

try:
    hn = fetch_hn()
    out["news"].extend(hn)
    print(f"news    {'Hacker News':32s} {len(hn):3d} items")
except Exception as e:
    out["errors"].append({"source": "Hacker News", "error": repr(e)})
    print("news    Hacker News FAILED", e, file=sys.stderr)

# Papers: Hugging Face daily papers
try:
    raw = json.loads(get("https://huggingface.co/api/daily_papers"))
    papers = []
    for p in raw:
        paper = p.get("paper", p)
        papers.append({
            "title": paper.get("title", "").strip(),
            "url": "https://arxiv.org/abs/" + paper.get("id", "") if paper.get("id") else p.get("paperUrl", ""),
            "published": p.get("publishedAt") or paper.get("publishedAt"),
            "summary": clip(strip_tags(paper.get("summary", ""))),
            "authors": ", ".join([a.get("name","") if isinstance(a, dict) else str(a) for a in (paper.get("authors") or [])][:3]),
            "upvotes": paper.get("upvotes"),
            "source": "Hugging Face Daily Papers",
        })
    out["hf_papers"] = papers
    print(f"papers  HF daily_papers {len(papers)} items")
except Exception as e:
    out["errors"].append({"source": "HF daily_papers", "error": repr(e)}); print("HF papers FAILED", e, file=sys.stderr)

# Papers: arXiv cs.AI newest
try:
    items = parse_feed(get("http://export.arxiv.org/api/query?search_query=cat:cs.AI&sortBy=submittedDate&sortOrder=descending&max_results=20"))
    for i in items: i["source"] = "arXiv cs.AI"
    out["arxiv_papers"] = items
    print(f"papers  arXiv cs.AI     {len(items)} items")
except Exception as e:
    out["errors"].append({"source": "arXiv", "error": repr(e)}); print("arXiv FAILED", e, file=sys.stderr)

# Models: OpenRouter
try:
    raw = json.loads(get("https://openrouter.ai/api/v1/models"))["data"]
    models = []
    for m in raw:
        models.append({
            "id": m.get("id"), "name": m.get("name"),
            "created": datetime.fromtimestamp(m.get("created", 0), timezone.utc).isoformat() if m.get("created") else None,
            "description": clip(strip_tags(m.get("description", "")), 300),
            "context_length": m.get("context_length"),
            "prompt_price": (m.get("pricing") or {}).get("prompt"),
            "completion_price": (m.get("pricing") or {}).get("completion"),
            "source": "OpenRouter",
            "url": "https://openrouter.ai/" + (m.get("id") or ""),
        })
    models.sort(key=lambda x: x["created"] or "", reverse=True)
    out["models"] = models
    print(f"models  OpenRouter      {len(models)} items  newest={models[0]['created'] if models else '-'}")
except Exception as e:
    out["errors"].append({"source": "OpenRouter", "error": repr(e)}); print("OpenRouter FAILED", e, file=sys.stderr)

# Page-only sources
def page_anthropic():
    h = get("https://www.anthropic.com/news").decode("utf-8", "replace")
    items = []
    # Next.js payload: {"slug":"...","title":"...","publishedAt":"..."} or href="/news/slug"
    seen = set()
    for m in re.finditer(r'href="(/news/[a-z0-9\-]+)"[^>]*>(.{0,400}?)</a>', h, re.S):
        url, body = "https://www.anthropic.com" + m.group(1), strip_tags(m.group(2))
        if url in seen or not body: continue
        seen.add(url)
        items.append({"title": clip(body, 140), "url": url, "published": None, "summary": "", "author": "Anthropic", "source": "Anthropic"})
    dates = re.findall(r'"publishedAt":"(\d{4}-\d{2}-\d{2}[^"]*)"', h)
    return items[:12], dates[:12]

try:
    items, dates = page_anthropic()
    out["anthropic_page"] = {"items": items, "dates": dates}
    print(f"page    Anthropic       {len(items)} links, {len(dates)} dates")
except Exception as e:
    out["errors"].append({"source": "Anthropic page", "error": repr(e)}); print("Anthropic FAILED", e, file=sys.stderr)

def page_batch():
    h = get("https://www.deeplearning.ai/the-batch").decode("utf-8", "replace")
    items = []
    for m in re.finditer(r'href="(https://www\.deeplearning\.ai/the-batch/[^"#?]+)"', h):
        u = m.group(1)
        if u.rstrip("/").endswith("the-batch"): continue
        if u not in [i["url"] for i in items]:
            items.append({"url": u, "title": "", "published": None})
    # try to grab titles + dates near links
    for it in items:
        slug = it["url"].rstrip("/").rsplit("/", 1)[-1]
        it["slug"] = slug
    return items[:8]

try:
    b = page_batch()
    out["batch_page"] = b
    print(f"page    The Batch       {len(b)} issue links")
except Exception as e:
    out["errors"].append({"source": "The Batch page", "error": repr(e)}); print("Batch FAILED", e, file=sys.stderr)

with open("data/raw/all.json", "w") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("errors:", len(out["errors"]))
