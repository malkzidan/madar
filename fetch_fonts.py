#!/usr/bin/env python3
"""Download the Arabic + Latin webfont subsets and rewrite @font-face to local files."""
import re, urllib.request, os

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36"}
FAMILIES = [
    ("IBM+Plex+Sans+Arabic:wght@400;500;600;700", "plex"),
    ("Rubik:wght@500;600;700", "rubik"),
    ("Newsreader:ital,wght@0,400;0,500;1,400", "newsreader"),
]
KEEP = {"arabic", "latin", "latin-ext"}

css_out = []
for q, slug in FAMILIES:
    url = f"https://fonts.googleapis.com/css2?family={q}&display=swap"
    css = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode()
    blocks = re.findall(r"/\*\s*([a-z\-]+)\s*\*/\s*(@font-face\s*\{.*?\})", css, re.S)
    for subset, block in blocks:
        if subset not in KEEP: continue
        m = re.search(r"url\((https://[^)]+\.woff2)\)", block)
        if not m: continue
        weight = re.search(r"font-weight:\s*(\d+)", block).group(1)
        style = re.search(r"font-style:\s*(\w+)", block).group(1)
        fname = f"{slug}-{weight}{'i' if style=='italic' else ''}-{subset}.woff2"
        path = f"assets/fonts/{fname}"
        if not os.path.exists(path):
            data = urllib.request.urlopen(urllib.request.Request(m.group(1), headers=UA), timeout=30).read()
            open(path, "wb").write(data)
        block = block.replace(m.group(1), f"fonts/{fname}")
        css_out.append(block)
    print(slug, "ok")

open("assets/fonts.css", "w").write("\n".join(css_out))
print("files:", len(os.listdir("assets/fonts")))
