#!/usr/bin/env python3
"""Build feed.xml from data/site.json.

The feed carries the same items the page does: newest first, English headline and
Arabic headline in the same item, the source, the excerpt, and a link to the original.
Nothing is invented here; it is a different view of site.json.
"""
import json
import html
import datetime as dt

site = json.load(open("data/site.json"))
SITE = site["site"]
name = SITE["name"]
tag = SITE["tagline"]

def esc(s):
    return html.escape((s or "").strip(), quote=True)

def rfc822(iso):
    try:
        d = dt.datetime.fromisoformat(iso)
    except Exception:
        d = dt.datetime.now(dt.timezone.utc)
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")

items = []
for i in site["news"]:
    en = i.get("title") or ""
    ar = i.get("title_ar") or ""
    body = []
    if i.get("summary_en"):
        body.append(f"<p>{esc(i['summary_en'])}</p>")
    if i.get("summary_ar"):
        body.append(f"<p dir=\"rtl\" lang=\"ar\">{esc(i['summary_ar'])}</p>")
    if i.get("so_what"):
        body.append(f"<p><strong>Why it matters:</strong> {esc(i['so_what'])}</p>")
    body.append(f"<p>{esc(i['source'])}</p>")
    items.append({
        "title": f"{en} / {ar}" if ar and ar != en else en,
        "link": i["url"],
        "desc": "".join(body),
        "date": rfc822(i.get("published")),
        "guid": i["url"],
        "cat": i["source"],
    })

items.sort(key=lambda x: dt.datetime.strptime(x["date"], "%a, %d %b %Y %H:%M:%S +0000"), reverse=True)
now = dt.datetime.now(dt.timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")

out = ['<?xml version="1.0" encoding="UTF-8"?>',
       '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/">',
       '<channel>',
       f'<title>{esc(name)} - {esc(tag)}</title>',
       '<link>https://malkzidan.github.io/madar/</link>',
       f'<description>{esc(tag)}. AI news from the source, in English with the Arabic beside it.</description>',
       '<language>en</language>',
       f'<lastBuildDate>{now}</lastBuildDate>',
       '<atom:link href="https://malkzidan.github.io/madar/feed.xml" rel="self" type="application/rss+xml"/>']
for it in items:
    out += ['<item>',
            f'<title>{esc(it["title"])}</title>',
            f'<link>{esc(it["link"])}</link>',
            f'<guid isPermaLink="true">{esc(it["guid"])}</guid>',
            f'<pubDate>{it["date"]}</pubDate>',
            f'<category>{esc(it["cat"])}</category>',
            f'<description><![CDATA[{it["desc"]}]]></description>',
            '</item>']
out += ['</channel>', '</rss>', '']
open("feed.xml", "w").write("\n".join(out))
print("feed.xml", len(items), "items")
