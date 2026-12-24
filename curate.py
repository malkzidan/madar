#!/usr/bin/env python3
"""Pick today's items out of data/raw/all.json -> data/curated.json (stable ids)."""
import json, hashlib, re
from datetime import datetime, timezone, timedelta

import os, urllib.request, html as _html
raw = json.load(open("data/raw/all.json"))
CACHE = "data/raw/desc_cache.json"
cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}

def og_desc(url):
    if not url: return ""
    if url in cache: return cache[url]
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; MalakAINews/1.0)"})
        h = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "replace")
        m = re.search(r'<meta[^>]+(?:property|name)="(?:og:description|description)"[^>]+content="([^"]{40,400})"', h)
        d = _html.unescape(m.group(1)) if m else ""
        if len(d) < 60:  # no usable meta description: take the first real paragraph
            body = re.sub(r"(?is)<(script|style|nav|header|footer)[^>]*>.*?</\1>", " ", h)
            for para in re.findall(r"(?is)<p[^>]*>(.*?)</p>", body):
                txt = _html.unescape(re.sub(r"<[^>]+>", " ", para))
                txt = re.sub(r"\s+", " ", txt).strip()
                if len(txt) >= 90 and not re.match(r"(?i)(cookie|we use|subscribe|sign up|advertisement|share this)", txt):
                    d = txt
                    break
        d = re.sub(r"\s+", " ", d).strip()
    except Exception:
        d = ""
    cache[url] = d
    return d
NOW = datetime(2026, 12, 24, tzinfo=timezone.utc)
WINDOW = NOW - timedelta(days=30)

def dt(s):
    try: return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception: return None

def iid(url, title):
    return hashlib.sha1(((url or "") + "|" + (title or "")).encode()).hexdigest()[:10]

def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()

def fresh(items):
    out = []
    for i in items:
        p = dt(i.get("published") or "")
        if p and p >= WINDOW and i.get("title"):
            out.append(i)
    return out

# ---------- NEWS ----------
news, seen = [], set()
by_src = {}
for i in raw["news"]:
    by_src.setdefault(i["source"], []).append(i)
NEWS_WINDOW = NOW - timedelta(days=7)
DENY = re.compile(r"(?i)(is making AI everyone|gets the right answer|reviews code 1\.5x|discover how|with GPT-6\.3 Astra, Hebbia|how a small wealth firm|puts ChatGPT, Codex|deaths at the border|surveillance video could reveal|ESP32-S3|sparked suspicions of AI cheating)")
# general tech desks: only keep a story if it is actually about AI
BROAD = {"The Guardian", "BBC News", "Engadget", "CNBC", "Ars Technica", "404 Media", "Rest of World", "Hacker News", "SiliconANGLE", "The Register"}
AIK = re.compile(r"(?i)\b(ai|a\.i\.|artificial intelligence|machine learning|llm|chatbot|chatgpt|claude|gemini|copilot|agent|agents|agentic|neural|model|models|robot|robots|robotics|algorithm|deepfake|openai|anthropic|deepmind|nvidia|data cent(?:er|re)|chip|chips|gpu|automation|training data|dataset|inference|prompt|hugging face|mistral|meta ai|self-driving)\b")
JUNKY = re.compile(r"(?i)^(we.re on a journey to advance|a blog post by|general science|machine intelligence|algorithms & theory|health & bioscience)")
pool = []
for src, items in by_src.items():
    for i in sorted(fresh(items), key=lambda x: x["published"], reverse=True):
        p = dt(i["published"])
        if not p or p < NEWS_WINDOW: continue
        k = norm(i["title"])
        if k in seen: continue
        if DENY.search(i["title"] or "") or DENY.search(i["summary"] or ""): continue
        if JUNKY.search((i.get("summary") or "").strip()): continue
        if src in BROAD and not AIK.search((i.get("title") or "") + " " + (i.get("summary") or "")):
            continue
        seen.add(k)
        pool.append(i)
# give thin summaries one chance at a real description, then drop what stays thin
for i in pool:
    if len((i.get("summary") or "")) < 70:
        d = og_desc(i.get("url"))
        if d: i["summary"] = d
pool = [i for i in pool if len((i.get("summary") or "")) >= 55 and not JUNKY.search((i.get("summary") or "").strip())]
# group by the day the reader lives in (Africa/Cairo = UTC+2)
def cairo_day(iso):
    return (dt(iso) + timedelta(hours=2)).date().isoformat()
pool.sort(key=lambda x: x["published"], reverse=True)
by_day = {}
for i in pool:
    by_day.setdefault(cairo_day(i["published"]), []).append(i)
news = []
for day in sorted(by_day, reverse=True):
    items = by_day[day]
    # an aggregator should fill gaps, not own the day
    hn = [i for i in items if i["source"] == "Hacker News"][:4]
    rest = [i for i in items if i["source"] != "Hacker News"]
    keep = set(id(i) for i in hn)
    merged = [i for i in items if i["source"] != "Hacker News" or id(i) in keep][:14]
    news.extend(merged)

# Anthropic (page-only), newest first as they appear on /news
ANTH = [
    ("Updating Claude's constitution",
     "We've updated Claude's constitution, which describes the character and behavior we're aiming for in training Claude.",
     "https://www.anthropic.com/news/updating-claudes-constitution", "2026-12-23"),
    ("Piloting a speed limit on AI self-improvement",
     "What we learned from holding a new frontier model back from capabilities research for 14 days.",
     "https://www.anthropic.com/news/piloting-a-speed-limit", "2026-12-22"),
    ("Expanding our safeguards on AI research",
     "Our Responsible Scaling Officer explains why Anthropic will block pretraining research on our next Opus model and slow how quickly Claude improves at LLM research and development.",
     "https://www.anthropic.com/news/expanding-safeguards-ai-research", "2026-12-21"),
    ("Advancing the Model Hardware Standard with Arm",
     "We're working with Arm and HHMI Janelia to expand the range of physical devices AI agents can operate through the Model Hardware Standard.",
     "https://www.anthropic.com/news/model-hardware-standard-arm", "2026-12-19"),
]
for t, s, u, d in ANTH:
    news.append({"title": t, "summary": s, "url": u, "published": d + "T12:00:00+00:00",
                 "source": "Anthropic", "source_url": "https://www.anthropic.com/news"})
news.sort(key=lambda x: x["published"], reverse=True)
for i in news:
    i["day"] = cairo_day(i["published"])
for i in news:
    if len((i.get("summary") or "")) < 70:
        d = og_desc(i.get("url"))
        if d: i["summary"] = d

# ---------- PEOPLE ----------
people = []
by_person = {}
for i in raw["people"]:
    by_person.setdefault(i["source"], []).append(i)
for who, items in by_person.items():
    items = sorted(fresh(items), key=lambda x: x["published"], reverse=True)[:2]
    for i in items:
        k = norm(i["title"])
        if k in seen: continue
        seen.add(k)
        people.append(i)
# Andrew Ng has no feed: The Batch, issue 384 (verified page)
people.append({
    "title": "OpenAI Bounces Back, Qwen4 Goes Local, Gemini's Live Model, RSI In Action",
    "summary": "The Batch News & Insights: The open weight model movement is at a precarious moment.",
    "url": "https://www.deeplearning.ai/the-batch/issue-384",
    "published": "2026-12-18T15:00:00+00:00",
    "source": "The Batch (Andrew Ng)", "source_url": "https://www.deeplearning.ai/the-batch",
})
for i in people:
    if len((i.get("summary") or "")) < 70 or (i.get("summary") or "").startswith("Hi, I’m"):
        d = og_desc(i.get("url"))
        if d and len(d) > len(i.get("summary") or ""): i["summary"] = d
people.sort(key=lambda x: x["published"], reverse=True)

# ---------- PAPERS ----------
hf = [p for p in raw.get("hf_papers", []) if p.get("title")]
hf.sort(key=lambda p: (p.get("upvotes") or 0), reverse=True)
papers, pseen = [], set()
for p in hf[:9]:
    pseen.add(norm(p["title"])[:60]); papers.append(p)
ax = [p for p in raw.get("arxiv_papers", []) if p.get("title")]
ax.sort(key=lambda p: p.get("published") or "", reverse=True)
for p in ax:
    k = norm(p["title"])[:60]
    if k in pseen: continue
    pseen.add(k); papers.append(p)
    if len(papers) >= 13: break

# ---------- MODELS ----------
models, mseen = [], set()
for m in raw.get("models", []):
    name = re.sub(r"\s*\((batch|free)\)\s*$", "", m["name"] or "", flags=re.I)
    if name.lower() in mseen: continue
    mseen.add(name.lower())
    m = dict(m); m["name"] = name
    m["title"] = name
    m["summary"] = m.get("description") or ""
    m["published"] = m.get("created")
    models.append(m)
    if len(models) >= 10: break

def pack(items, kind):
    out = []
    for i in items:
        out.append({
            "id": iid(i.get("url"), i.get("title")),
            "kind": kind,
            "source": i.get("source"),
            "source_url": i.get("source_url"),
            "author": i.get("author") or "",
            "title": i.get("title"),
            "url": i.get("url"),
            "published": i.get("published"),
            **({"day": i["day"]} if i.get("day") else {}),
            "summary": i.get("summary") or "",
            **({"authors": i.get("authors"), "upvotes": i.get("upvotes")} if kind == "paper" else {}),
            **({"context_length": i.get("context_length"), "prompt_price": i.get("prompt_price"),
                "completion_price": i.get("completion_price")} if kind == "model" else {}),
        })
    return out

site = {
    "built_at": NOW.isoformat(),
    "news": pack(news, "news"),
    "people": pack(people, "people"),
    "papers": pack(papers, "paper"),
    "models": pack(models, "model"),
}
json.dump(cache, open(CACHE, "w"), ensure_ascii=False)
json.dump(site, open("data/curated.json", "w"), ensure_ascii=False, indent=1)
print({k: len(v) for k, v in site.items() if isinstance(v, list)})

for sec in ("people", "news", "papers", "models"):
    print(f"\n================ {sec.upper()} ================")
    for n, i in enumerate(site[sec], 1):
        extra = ""
        if sec == "models": extra = f" | ctx {i['context_length']} | in {i['prompt_price']} out {i['completion_price']}"
        if sec == "papers": extra = f" | upvotes {i.get('upvotes')}"
        print(f"\n[{sec[:2].upper()}{n:02d}] {i['id']} | {i['source']} | {(i['published'] or '')[:10]}{extra}")
        print(f"  T: {i['title']}")
        if i['summary']: print(f"  S: {i['summary'][:340]}")
