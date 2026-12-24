#!/usr/bin/env python3
"""Fill the Arabic for anything that does not have it yet, using Groq.

Rules this file lives by:
  - Nothing here can fail the build. Missing key, timeout, rate limit, a reply
    that is not the shape we asked for: the item is skipped, the run continues,
    and the card ships English-only with no Arabic button.
  - Results are cached in data/ar_cache.json, so a page or a card is translated
    once and never again, and a bad run cannot lose earlier work.
  - The style is the site's style, not a translator's: a person's sentence,
    technical words stay in English inside the Arabic.
"""
import json
import os
import re
import sys
import urllib.request

KEY = os.environ.get("GROQ_API_KEY", "").strip()
MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
URL = "https://api.groq.com/openai/v1/chat/completions"
CACHE = "data/ar_cache.json"

STYLE = (
    "You write the Arabic edition of a small AI news site for an Egyptian computer-science "
    "student. Write like a person explaining something to a friend, in clear Egyptian-flavoured "
    "MSA: short sentences, no formal flourishes, no literal translation of English word order. "
    "Keep technical terms in English inside the Arabic (model, agent, fine-tune, benchmark, "
    "GPU, API, token, open-weight). Keep company and product names as they are. "
    "Never add facts that are not in the source. Never add opinion."
)


def call(system, user, timeout=40):
    if not KEY:
        return None
    body = json.dumps({
        "model": MODEL,
        "temperature": 0.3,
        "max_tokens": 700,
        "response_format": {"type": "json_object"},
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    }).encode()
    req = urllib.request.Request(URL, data=body, headers={
        "Authorization": "Bearer " + KEY,
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=timeout) as f:
        d = json.loads(f.read().decode())
    return json.loads(d["choices"][0]["message"]["content"])


def clean(s):
    s = re.sub(r"\s+", " ", (s or "")).strip()
    return s


def main():
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {"items": {}, "pages": {}}
    cache.setdefault("items", {})
    cache.setdefault("pages", {})
    done = skipped = 0

    if not KEY:
        print("translate: no GROQ_API_KEY, skipping (cards stay English-only)")
        return

    site = json.load(open("data/site.json"))
    todo = [i for i in site.get("news", []) if not i.get("title_ar")][:40]
    for i in todo:
        if i["id"] in cache["items"]:
            continue
        try:
            r = call(STYLE + " Reply with JSON: {\"title\": \"...\", \"summary\": \"...\"}.",
                     f"Headline: {i['title']}\n\nExcerpt: {i.get('summary_en') or ''}\n\n"
                     f"Source: {i['source']}. Write the Arabic title and a two-sentence Arabic summary.")
            t, s = clean(r.get("title")), clean(r.get("summary"))
            if not t or not s:
                raise ValueError("empty")
            cache["items"][i["id"]] = [t, s]
            done += 1
        except Exception as e:
            skipped += 1
            print(f"translate: skipped {i['id']}: {e}", file=sys.stderr)

    reading = json.load(open("data/reading.json")) if os.path.exists("data/reading.json") else {"books": []}
    for b in reading.get("books", []):
        for p in b["pages"]:
            k = f"{b['id']}:{p['n']}"
            if k in cache["pages"] or p.get("ar"):
                continue
            try:
                r = call(STYLE + " Reply with JSON: {\"ar\": \"...\", \"why\": \"...\"}.",
                         f"Book: {b['title']}. Section: {p['head']}.\n\nText:\n{p['en']}\n\n"
                         "Write the Arabic of this passage, then one short Arabic sentence explaining "
                         "why this page matters to someone learning the subject.")
                ar, why = clean(r.get("ar")), clean(r.get("why"))
                if not ar:
                    raise ValueError("empty")
                cache["pages"][k] = [ar, why]
                done += 1
            except Exception as e:
                skipped += 1
                print(f"translate: skipped page {k}: {e}", file=sys.stderr)
            if done >= 40:
                break

    json.dump(cache, open(CACHE, "w"), ensure_ascii=False, indent=1)
    print(f"translate: {done} written, {skipped} skipped")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # never fail a build over translation
        print(f"translate: gave up ({e}); cards stay English-only", file=sys.stderr)
