"""Tìm URL bài báo và tải nội dung vào data/raw/articles.jsonl.

Lệnh phổ biến:
  python src/crawl.py discover
  python src/crawl.py fetch --limit 3500
  python src/crawl.py fetch --urls-file my_urls.txt

Lệnh fetch kiểm tra robots.txt, giới hạn tốc độ theo domain và bỏ qua URL
đã tải. Phần nội dung chính được lấy bằng bộ lọc của crawl4ai.
"""
import argparse
import asyncio
import html
import json
import random
import re
import time
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, urlunparse

import yaml
from tqdm import tqdm
from crawl4ai import AsyncWebCrawler, BrowserConfig, CacheMode, CrawlerRunConfig
from crawl4ai.content_filter_strategy import PruningContentFilter
from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
URLS_FILE = RAW / "urls.jsonl"
ARTICLES_FILE = RAW / "articles.jsonl"
SEEDS = ROOT / "config" / "seeds.yaml"

PUBLISHED_KEYS = [
    "article:published_time", "og:article:published_time", "datePublished",
    "published_time", "pubdate", "date", "og:updated_time", "article:modified_time",
]


# Các hàm dùng chung
def canon_url(u: str) -> str:
    p = urlparse(u.strip())
    return urlunparse((p.scheme, p.netloc.lower(), p.path.rstrip("/") or "/", "", "", ""))


def reg_domain(netloc: str) -> str:
    parts = netloc.lower().split(":")[0].split(".")
    return ".".join(parts[-3:]) if parts[-2:] in (["com", "vn"], ["co", "uk"], ["co", "kr"]) else ".".join(parts[-2:])


def looks_like_article(url: str, base_netloc: str, exclude: list[str]) -> bool:
    p = urlparse(url)
    if reg_domain(p.netloc) != reg_domain(base_netloc):
        return False
    path = p.path.lower()
    if any(x in path for x in exclude):
        return False
    if re.search(r"\.(?:avif|gif|jpe?g|png|svg|webp|mp4|webm|mov|pdf)$", path):
        return False
    last = path.rstrip("/").split("/")[-1]
    # URL bài thường có slug dài hoặc phần mở rộng của trang tin.
    return last.count("-") >= 3 or last.endswith((".html", ".htm", ".chn"))


def page_url(listing: str, page_param: str, n: int) -> str:
    if n == 1 or not page_param:
        return listing
    return listing + page_param.format(n=n)


def read_jsonl(path: Path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def fetch_sitemap_urls(sitemap_url: str, depth: int = 0, max_sitemaps: int = 50) -> list[str]:
    req = urllib.request.Request(sitemap_url, headers={"User-Agent": "Mozilla/5.0 (academic NLP project)"})
    try:
        xml = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    except Exception as e:  # noqa: BLE001
        print(f"  ! sitemap lỗi {sitemap_url}: {e}")
        return []
    locs = [
        html.unescape(loc)
        for loc in re.findall(r"<(?:[\w.-]+:)?loc>\s*(.*?)\s*</(?:[\w.-]+:)?loc>", xml, flags=re.S)
    ]
    if "<sitemapindex" in xml and depth < 2:
        out = []
        for loc in locs[:max_sitemaps]:
            out += fetch_sitemap_urls(loc, depth + 1, max_sitemaps)
        return out
    return locs


# Tìm URL từ trang chuyên mục và sitemap
async def discover():
    cfg = yaml.safe_load(SEEDS.read_text(encoding="utf-8"))
    exclude = cfg.get("exclude_url_parts", [])
    known = {r["url"] for r in read_jsonl(URLS_FILE)}
    run_cfg = CrawlerRunConfig(cache_mode=CacheMode.BYPASS, check_robots_txt=True,
                               page_timeout=45000, remove_overlay_elements=True)
    new_rows = []

    async with AsyncWebCrawler(config=BrowserConfig(headless=True, verbose=False)) as crawler:
        for src in cfg["sources"]:
            base = urlparse(src["listing"]).netloc
            empty_streak, found = 0, 0
            print(f"[discover] {src['name']}")
            for n in range(1, src.get("max_pages", 1) + 1):
                url = page_url(src["listing"], src.get("page_param", ""), n)
                try:
                    res = await crawler.arun(url=url, config=run_cfg)
                except Exception as e:  # noqa: BLE001
                    print(f"  ! {url}: {e}")
                    break
                if not res.success:
                    print(f"  ! {url}: {res.status_code} {str(res.error_message)[:80]}")
                    break
                links = [canon_url(l["href"]) for l in res.links.get("internal", []) if l.get("href")]
                arts = [l for l in dict.fromkeys(links) if looks_like_article(l, base, exclude) and l not in known]
                for a in arts:
                    known.add(a)
                    new_rows.append({"url": a, "source": src["name"], "lang_hint": src["lang"]})
                found += len(arts)
                empty_streak = empty_streak + 1 if not arts else 0
                if empty_streak >= 3:
                    break
                await asyncio.sleep(1.0 + random.random())
            print(f"  -> {found} URL mới")

    for sitemap in cfg.get("sitemaps", []) or []:
        if isinstance(sitemap, dict):
            sm = sitemap["url"]
            include = sitemap.get("include", [])
            max_sitemaps = sitemap.get("max_sitemaps", 50)
        else:
            sm, include, max_sitemaps = sitemap, [], 50
        base = urlparse(sm).netloc
        for u in fetch_sitemap_urls(sm, max_sitemaps=max_sitemaps):
            u = canon_url(u)
            if (u not in known and looks_like_article(u, base, exclude)
                    and (not include or any(re.search(pattern, u, re.IGNORECASE) for pattern in include))):
                known.add(u)
                new_rows.append({"url": u, "source": f"sitemap:{base}", "lang_hint": "?"})

    with URLS_FILE.open("a", encoding="utf-8") as f:
        for r in new_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"Đã thêm {len(new_rows)} URL. Tổng: {len(known)} -> {URLS_FILE}")


# Tải nội dung bài báo
class Politeness:
    """Đảm bảo khoảng cách tối thiểu giữa 2 request tới cùng 1 domain."""

    def __init__(self, delay: float):
        self.delay = delay
        self.locks = defaultdict(asyncio.Lock)
        self.last = defaultdict(float)

    async def wait(self, domain: str):
        async with self.locks[domain]:
            gap = self.last[domain] + self.delay - time.monotonic()
            if gap > 0:
                await asyncio.sleep(gap)
            self.last[domain] = time.monotonic()


async def fetch(limit: int, concurrency: int, delay: float, urls_file: str | None):
    if urls_file:
        rows = [{"url": canon_url(l), "source": urlparse(l).netloc, "lang_hint": "?"}
                for l in Path(urls_file).read_text().split() if l.startswith("http")]
    else:
        rows = read_jsonl(URLS_FILE)
    done = {r["url"] for r in read_jsonl(ARTICLES_FILE)}
    todo = [r for r in rows if r["url"] not in done]
    random.shuffle(todo)                       # trộn để các domain xen kẽ nhau
    todo = todo[: max(0, limit - len(done))]
    print(f"Đã có {len(done)} bài, sẽ tải thêm {len(todo)} bài.")
    if not todo:
        return

    md_gen = DefaultMarkdownGenerator(
        content_filter=PruningContentFilter(threshold=0.45, threshold_type="dynamic"),
        options={"ignore_links": True, "ignore_images": True, "skip_internal_links": True},
    )
    run_cfg = CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS, check_robots_txt=True, markdown_generator=md_gen,
        excluded_tags=["nav", "footer", "header", "aside", "form", "script", "style"],
        remove_overlay_elements=True, exclude_external_links=True,
        word_count_threshold=20, page_timeout=45000,
    )
    sem = asyncio.Semaphore(concurrency)
    polite = Politeness(delay)
    stats = defaultdict(int)
    out = ARTICLES_FILE.open("a", encoding="utf-8")
    bar = tqdm(total=len(todo), desc="fetch")

    async def worker(crawler, row):
        async with sem:
            await polite.wait(urlparse(row["url"]).netloc)
            try:
                res = await crawler.arun(url=row["url"], config=run_cfg)
                if not res.success:
                    stats[f"fail_{res.status_code}"] += 1
                    return
                md = res.markdown
                text = (getattr(md, "fit_markdown", "") or getattr(md, "raw_markdown", "") or str(md)).strip()
                if len(text.split()) < 80:
                    stats["too_short"] += 1
                    return
                meta = res.metadata or {}
                published = next((meta[k] for k in PUBLISHED_KEYS if meta.get(k)), None)
                out.write(json.dumps({
                    "url": row["url"], "source": row["source"], "lang_hint": row["lang_hint"],
                    "title": meta.get("og:title") or meta.get("title"), "published": published,
                    "text": text, "crawled_at": datetime.now(timezone.utc).isoformat(),
                }, ensure_ascii=False) + "\n")
                out.flush()
                stats["ok"] += 1
            except Exception as e:  # noqa: BLE001
                stats["exception"] += 1
                tqdm.write(f"  ! {row['url']}: {str(e)[:100]}")
            finally:
                bar.update(1)

    async with AsyncWebCrawler(config=BrowserConfig(headless=True, verbose=False)) as crawler:
        await asyncio.gather(*(worker(crawler, r) for r in todo))
    out.close()
    bar.close()
    print("Kết quả:", dict(stats))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("discover")
    f = sub.add_parser("fetch")
    f.add_argument("--limit", type=int, default=3500, help="tổng số bài tối đa (tính cả bài đã có)")
    f.add_argument("--concurrency", type=int, default=6)
    f.add_argument("--delay", type=float, default=1.5, help="giây tối thiểu giữa 2 request cùng domain")
    f.add_argument("--urls-file", default=None)
    a = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    if a.cmd == "discover":
        asyncio.run(discover())
    else:
        asyncio.run(fetch(a.limit, a.concurrency, a.delay, a.urls_file))
