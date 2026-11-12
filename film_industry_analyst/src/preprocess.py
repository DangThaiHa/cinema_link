"""Làm sạch và lọc bài báo trước khi trích xuất.

Đọc data/raw/articles.jsonl; ghi data/processed/docs.jsonl và
data/processed/preprocess_stats.json. Các bước gồm chuẩn hóa URL và Unicode,
làm sạch nội dung, lọc ngôn ngữ/chủ đề/độ dài, loại bài gần trùng và chuẩn
hóa ngày đăng.
"""
import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

from datasketch import MinHash, MinHashLSH
from langdetect import DetectorFactory, detect
from tqdm import tqdm

DetectorFactory.seed = 0
ROOT = Path(__file__).resolve().parents[1]
IN = ROOT / "data" / "raw" / "articles.jsonl"
OUT = ROOT / "data" / "processed" / "docs.jsonl"
STATS = ROOT / "data" / "processed" / "preprocess_stats.json"

MIN_WORDS = 120
MIN_FILM_HITS = 4
DEDUP_THRESHOLD = 0.8

FILM_KW = re.compile(
    r"\b(film|films|movie|movies|actor|actress|director|directed|studio|box office|streaming|netflix|"
    r"oscar|cast|casting|trailer|sequel|franchise|premiere|festival|blockbuster|screenplay|starring|"
    r"phim|diễn viên|đạo diễn|phòng vé|rạp|bom tấn|điện ảnh|liên hoan phim|hãng phim|đề cử|vai diễn|"
    r"nam chính|nữ chính|đóng chính|kịch bản|ra mắt)\b", re.I)

BOILERPLATE = re.compile(
    r"^(sign up|subscribe|newsletter|advertisement|related|read more|read also|more from|share this|"
    r"follow us|click here|copyright|all rights reserved|cookie|privacy policy|terms of|"
    r"đọc thêm|xem thêm|bài liên quan|tin liên quan|theo dõi|đăng ký|quảng cáo|bình luận|chia sẻ|"
    r"nguồn:|ảnh:|video:|photo:|image:|getty|reuters|ap photo|credit:)", re.I)

MD_IMG = re.compile(r"!\[[^\]]*\]\([^)]*\)")
MD_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
HTML_TAG = re.compile(r"<[^>]+>")
URL_RE = re.compile(r"https?://\S+")


def canon_url(u: str) -> str:
    u = re.sub(r"[?#].*$", "", u.strip())
    return u.rstrip("/").lower()


def clean_text(md: str) -> str:
    md = unicodedata.normalize("NFC", md)
    md = MD_IMG.sub("", md)
    md = MD_LINK.sub(r"\1", md)
    md = HTML_TAG.sub(" ", md)
    md = URL_RE.sub("", md)
    md = md.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    lines = []
    for ln in md.splitlines():
        ln = re.sub(r"^[#>\-\*\s]+", "", ln)          # bỏ ký hiệu heading / bullet / quote
        ln = re.sub(r"[*_`]{1,3}", "", ln).strip()
        if not ln or BOILERPLATE.match(ln):
            continue
        if len(ln.split()) < 4:                       # dòng quá ngắn: menu / caption / tag
            continue
        lines.append(ln)
    return re.sub(r"[ \t\u00a0]+", " ", "\n".join(lines)).strip()


def norm_date(s):
    if not s:
        return None
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(s))
    return m.group(0) if m else None


def shingles(text: str, k: int = 5):
    w = re.findall(r"\w+", text.lower())
    return {" ".join(w[i:i + k]) for i in range(max(1, len(w) - k + 1))}


def main():
    st = Counter()
    seen_urls = set()
    lsh = MinHashLSH(threshold=DEDUP_THRESHOLD, num_perm=64)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    kept_by_source, kept_by_lang = Counter(), Counter()

    with IN.open(encoding="utf-8") as f, OUT.open("w", encoding="utf-8") as out:
        for line in tqdm(f, desc="preprocess"):
            r = json.loads(line)
            st["raw"] += 1
            cu = canon_url(r["url"])
            if cu in seen_urls:
                st["drop_dup_url"] += 1
                continue
            seen_urls.add(cu)

            text = clean_text(r["text"])
            n_words = len(text.split())
            if n_words < MIN_WORDS:
                st["drop_short"] += 1
                continue
            try:
                lang = detect(text[:1500])
            except Exception:  # noqa: BLE001
                st["drop_lang_err"] += 1
                continue
            if lang not in ("en", "vi"):
                st["drop_lang_other"] += 1
                continue
            if len(FILM_KW.findall(text)) < MIN_FILM_HITS:
                st["drop_off_topic"] += 1
                continue

            mh = MinHash(num_perm=64)
            for s in shingles(text):
                mh.update(s.encode("utf-8"))
            if lsh.query(mh):
                st["drop_near_dup"] += 1
                continue
            doc_id = hashlib.sha1(cu.encode()).hexdigest()[:12]
            lsh.insert(doc_id, mh)

            out.write(json.dumps({
                "doc_id": doc_id, "url": r["url"], "source": r["source"], "lang": lang,
                "title": (r.get("title") or "").strip(), "published": norm_date(r.get("published")),
                "n_words": n_words, "text": text,
            }, ensure_ascii=False) + "\n")
            st["kept"] += 1
            kept_by_source[r["source"]] += 1
            kept_by_lang[lang] += 1

    stats = dict(st)
    stats["kept_by_source"] = dict(kept_by_source)
    stats["kept_by_lang"] = dict(kept_by_lang)
    STATS.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
