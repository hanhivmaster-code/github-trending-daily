#!/usr/bin/env python3
"""Lay danh sach repo tren https://github.com/trending (chay trong GitHub Actions).

Ghi ra:
  data/latest.json                 ban moi nhat
  data/YYYY/YYYY-MM-DD.json        luu tru theo ngay
Khong can thu vien ngoai.
"""
import datetime as dt
import html
import json
import os
import re
import sys
import time
import urllib.request

# (khoa, nhan, url). "all" la trang Trending chinh.
PAGES = [
    ("all", "Tất cả ngôn ngữ", "https://github.com/trending?since=daily"),
    ("python", "Python", "https://github.com/trending/python?since=daily"),
    ("typescript", "TypeScript", "https://github.com/trending/typescript?since=daily"),
    ("javascript", "JavaScript", "https://github.com/trending/javascript?since=daily"),
    ("weekly", "Cả tuần (mọi ngôn ngữ)", "https://github.com/trending?since=weekly"),
]

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"


def fetch(url):
    last = None
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            last = e
            print(f"retry {url}: {e}", file=sys.stderr)
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"cannot fetch {url}: {last}")


def text(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def num(s):
    m = re.search(r"[\d,]+", s or "")
    return int(m.group(0).replace(",", "")) if m else 0


def parse(page):
    repos = []
    print(f"  <article> tags: {page.count('<article')}", file=sys.stderr)
    arts = re.findall(r'<article\b[^>]*class="[^"]*Box-row[^"]*"[^>]*>(.*?)</article>', page, re.S)
    for art in arts:
        m = re.search(r'<h2\b.*?href="/([^"/?#]+/[^"/?#]+)"', art, re.S)
        if not m:
            continue
        rank = len(repos) + 1
        full = m.group(1).strip()
        desc = re.search(r'<p class="col-9[^"]*"[^>]*>(.*?)</p>', art, re.S)
        lang = re.search(r'itemprop="programmingLanguage">([^<]*)<', art)
        stars = re.search(r'href="/' + re.escape(full) + r'/stargazers"[^>]*>(.*?)</a>', art, re.S)
        forks = re.search(r'href="/' + re.escape(full) + r'/forks"[^>]*>(.*?)</a>', art, re.S)
        today = re.search(r'([\d,]+)\s+stars?\s+(today|this week|this month)', text(art))
        repos.append({
            "rank": rank,
            "full_name": full,
            "url": f"https://github.com/{full}",
            "description": text(desc.group(1)) if desc else "",
            "language": text(lang.group(1)) if lang else None,
            "stars": num(text(stars.group(1))) if stars else 0,
            "forks": num(text(forks.group(1))) if forks else 0,
            "stars_period": num(today.group(1)) if today else 0,
        })
    return repos


def main():
    now = dt.datetime.now(dt.timezone.utc)
    out = {"scraped_at": now.strftime("%Y-%m-%dT%H:%MZ"), "date": now.date().isoformat(), "lists": {}}
    for key, label, url in PAGES:
        try:
            repos = parse(fetch(url))
        except Exception as e:
            print(e, file=sys.stderr)
            repos = []
        out["lists"][key] = {"label": label, "url": url, "repos": repos}
        print(f"{key}: {len(repos)} repos", file=sys.stderr)
        time.sleep(2)
    if not out["lists"]["all"]["repos"]:
        sys.exit("Trang Trending chinh khong co repo nao: co the GitHub da doi HTML.")
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
    day_dir = os.path.join(root, now.strftime("%Y"))
    os.makedirs(day_dir, exist_ok=True)
    for path in (os.path.join(root, "latest.json"), os.path.join(day_dir, f"{out['date']}.json")):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
