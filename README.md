# مَدار · Madar

A small, static AI news site: what happened today, what the new models are, in English
with the Arabic beside it. No dashboard, no feed reader, no build step on the server.

- **Five sections:** People, News, Papers, Books, Quotes.
- **News by day:** a strip of dates at the top, one day on screen at a time, newest first.
- **Bilingual:** the English is what the source published. Every card carries a short
  Arabic version behind the «العربية» button, written for this site.
- **Quote of the day:** one line from a tech book, verbatim, at the top of every section.
- **RSS:** `feed.xml` carries the same news, newest first, with both headlines.
- **Single file:** `madar.html` is the whole site in one file, fonts and data included,
  and opens with no internet.

## How it is built

Everything is stdlib Python, no dependencies.

```
python3 fetch.py          # every source -> data/raw/all.json
python3 curate.py         # clean, dedupe, group by Cairo day -> data/curated.json
python3 build.py          # merge the Arabic, write data/site.json + data/site.js
python3 build_single.py   # inline fonts, CSS and data -> madar.html
python3 build_rss.py      # feed.xml
```

`fetch.py` reads RSS/Atom feeds, the Hugging Face daily-papers API, arXiv, the OpenRouter
model catalogue, the Anthropic news page, The Batch, and Hacker News for the stories the
desks miss. `curate.py` strips feed furniture, backfills thin summaries from the article
page, and keeps at most 14 items per day.

The site's name and tagline live in one place: `SITE` at the top of `build.py`.

Arabic for each item lives in `ar_people_news.py`, `ar_more.py`, `ar_lab.py` and `ar_new.py`,
keyed by the id `curate.py` gives the item. A card without a translation simply shows no
Arabic button; it never shows English inside the Arabic block.

## Publishing

The page is plain static files at the repository root: `index.html`, `assets/`, `data/`,
`feed.xml`, `madar.html`. GitHub Pages serves them directly, no build step.

`.github/workflows/daily.yml` runs fetch, curate, build, single-file and feed once a day
(06:15 Cairo), commits the refreshed `data/site.json`, `feed.xml` and `madar.html`, then
deploys to Pages.

### One-time Pages setup

1. Repository → **Settings → Pages**.
2. **Source:** *Deploy from a branch* is **not** used here; the workflow deploys an artifact.
   Leave **Build and deployment → Source** on **GitHub Actions**.
3. **Settings → Actions → General → Workflow permissions:** *Read and write permissions*
   (the daily job commits the refreshed data back to the repo).
4. Run the workflow once by hand (**Actions → Daily rebuild → Run workflow**) so the first
   deployment goes green. Until that run finishes, the Pages URL returns 404.
5. The site is then at `https://<user>.github.io/madar/` and the feed at
   `https://<user>.github.io/madar/feed.xml`.

## What is fetched and what is written by hand

Fetched, with the original link and timestamp on every card: news, people, papers, models.

Written for this site, and labelled as such where it appears: the Arabic for each card,
the book shelf (six free books, hand-picked), and the choice of quotes. The quote texts
themselves are the authors'.
