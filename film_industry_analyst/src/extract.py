"""Trích xuất quan hệ từ bài báo bằng các mẫu câu và alias viết sẵn.

Mỗi quan hệ lưu lại câu bằng chứng. Danh sách alias nằm trong
config/aliases.yaml. Script không sử dụng dịch vụ hoặc mô hình bên ngoài.
"""
import argparse
import json
import random
import re
from pathlib import Path

import yaml
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "data" / "processed" / "docs.jsonl"
OUT = ROOT / "data" / "extracted" / "extractions.jsonl"
ALIASES = yaml.safe_load((ROOT / "config" / "aliases.yaml").read_text(encoding="utf-8"))
EXTRACTOR = "rules-v14"

CAP = r"A-ZÀ-ÖØ-Þ"
WORD = rf"[{CAP}][\wÀ-ÖØ-öø-ÿ’'.:&-]*"
CONNECTOR = r"(?:of|the|and|for|to|on|at|in|a|an|de|van|von|da|di|&)"
NAME = rf"{WORD}(?:\s+(?:{CONNECTOR}\s+)*{WORD})*"
GENERIC_FILM = r"(?i:(?:(?:the|this|upcoming|new)\s+)?(?:film|movie|series|feature|documentary))"
HEDGE = re.compile(
    r"\b(reportedly|rumou?red|rumou?r|allegedly|in talks|may|might|could|"
    r"đang đàm phán|tin đồn|có thể|được cho là)\b",
    re.IGNORECASE,
)
SENTENCE_SPLIT = re.compile(r"(?<=[!?])\s+|(?<=\.)\s+(?=(?:[\"'“‘]?[A-ZÀ-ÖØ-Þ]))")
ABBREVIATIONS = re.compile(r"\b(jr|sr|mr|mrs|ms|dr|prof)\.", re.IGNORECASE)
GENERIC_LEADS = {
    "a", "an", "the", "this", "that", "film", "movie", "actor", "actress",
    "director", "he", "she", "they", "it", "who", "whom", "among", "while",
    "include", "including", "other", "many", "voice", "spin", "spin-off", "potential",
    "trailer", "season", "as", "along", "plus", "with", "and", "ninth", "territory",
    "outside", "were", "also", "bộ phim", "phim",
}
PREFIXES = {
    "FILM": re.compile(r"^(?:(?:the|a|an)\s+)?(?:film|movie|series)\s+", re.IGNORECASE),
    "PERSON": re.compile(
        r"^(?:(?:the|a|an)\s+)?(?:(?:actor|actress|director|writer)\s+|"
        r"(?:Oscar|Emmy|BAFTA)\s+winner\s+|(?:past|former)\s+(?:Academy Award|Oscar)\s+nominees?\s+|"
        r"(?:plus\s+)?(?:special\s+)?guest\s+stars?\s+)",
        re.IGNORECASE,
    ),
}
QUOTED_TITLE = re.compile(r"[\"'“‘](?P<name>[^\"'“’]{2,80})[\"'”’]")
FILM_TITLE_CONTEXT = re.compile(
    r"\b(trailer|film|movie|series|sequel|reboot|adaptation|thriller|drama|comedy|"
    r"horror|documentary|biopic|action|cast|starring|release|premiere|streaming|"
    r"box office)\b",
    re.IGNORECASE,
)
GENERIC_FILMS = {
    "film", "movie", "series", "show", "feature", "feature film", "project",
    "the film", "the movie", "the series", "this film", "this movie", "the feature",
    "upcoming film", "upcoming movie", "untitled film", "untitled movie",
    "new film", "new movie", "feature", "documentary",
}


def _alias_index(entity_type):
    lookup = {}
    for canonical, forms in (ALIASES.get(entity_type) or {}).items():
        for form in [canonical, *(forms or [])]:
            lookup[form.casefold()] = canonical
    return lookup


def _alias_regex(entity_type):
    forms = list(_alias_index(entity_type))
    if not forms:
        return r"(?!)"
    forms.sort(key=len, reverse=True)
    alternatives = "|".join(re.escape(form) for form in forms)
    return rf"(?i:(?<!\w)(?:{alternatives})(?!\w))"


ORG_TYPES = {
    **{form: "STUDIO" for form in _alias_index("STUDIO")},
    **{form: "PLATFORM" for form in _alias_index("PLATFORM")},
    **{form: "AGENCY" for form in _alias_index("AGENCY")},
}
ORG_REGEX = "(?:" + "|".join(
    re.escape(form) for form in sorted(ORG_TYPES, key=len, reverse=True)
) + ")"
ORG_REGEX = rf"(?i:(?<!\w){ORG_REGEX}(?!\w))"
ORG_LOOKUP = {
    **_alias_index("STUDIO"),
    **_alias_index("PLATFORM"),
    **_alias_index("AGENCY"),
}
AWARD_REGEX = _alias_regex("AWARD")
AWARD_ALIAS_REGEX = AWARD_REGEX
AWARD_LOOKUP = _alias_index("AWARD")
GENERIC_AWARD_REGEX = re.compile(
    r"^(?:audience award|people'?s choice award|grand jury prize|jury prize|"
    r"best (?:picture|film|director|actor|actress|supporting actor|supporting actress|"
    r"original screenplay|adapted screenplay|international feature|documentary|"
    r"animated feature|original song|original score))$",
    re.IGNORECASE,
)
AWARD_REGEX = (
    rf"(?:{AWARD_ALIAS_REGEX}|(?i:(?<!\w)(?:audience award|people'?s choice award|"
    rf"grand jury prize|jury prize|best (?:picture|film|director|actor|actress|"
    rf"supporting actor|supporting actress|original screenplay|adapted screenplay|"
    rf"international feature|documentary|animated feature|original song|original score))(?!\w)))"
)
FRANCHISE_REGEX = _alias_regex("FRANCHISE")
FRANCHISE_LOOKUP = _alias_index("FRANCHISE")


def _patterns():
    return [
        (rf"^(?P<head>{NAME})\s+(?:(?:is|was|will be|set to)\s+)?"
         rf"(?:stars?|starred|starring|appears|featured)\s+"
         rf"(?:as\s+{NAME}\s+)?in\s+(?P<tail>{NAME})",
         "STARRED_IN", "PERSON", "FILM"),
        (rf"^(?P<head>.+?)\s+(?:stars?|starred|starring)\s+in\s+(?P<tail>{NAME})",
         "STARRED_IN", "PERSON", "FILM"),
        (rf"^(?P<head>{NAME})\s+(?:has been|was|is)\s+cast\s+in\s+(?P<tail>{NAME})",
         "STARRED_IN", "PERSON", "FILM"),
        (rf"^(?P<head>{NAME})\s+(?:was\s+)?cast\s+as\s+{NAME}\s+in\s+(?P<tail>{NAME})",
         "STARRED_IN", "PERSON", "FILM"),
        (rf"^(?P<head>.+?)\s+(?:rounds? out|joins?)\s+(?:the\s+)?"
         rf"(?:movie|film|series)(?:'s)?\s+cast\s+(?:for|of)\s+(?P<tail>{NAME})",
         "STARRED_IN", "PERSON", "FILM"),
        (rf"^(?P<head>{NAME})\s+features?\s+"
         rf"(?P<tail>{NAME})",
         "STARRED_IN", "FILM", "PERSON"),
        (rf"^(?P<head>{NAME})(?:,\s+(?:(?:directed|written|produced) by {NAME}))*,?\s+"
         rf"(?:features?|stars?)\s+(?P<tail>(?!in\b).+?)(?=[!?]|$|\.(?=\s*$))",
         "STARRED_IN", "FILM", "PERSON"),
        (rf"^(?P<head>{NAME})[,]?\s+(?:starring|featuring)\s+(?P<tail>{NAME})",
         "STARRED_IN", "FILM", "PERSON"),
        (rf"^(?P<head>{NAME})[,]?\s+starring\s+(?P<tail>.+?)(?=[!?]|$|\.(?=\s*$))",
         "STARRED_IN", "FILM", "PERSON"),
        (rf"^(?P<head>{NAME})\s+(?:was|is|will be)\s+directed by\s+(?P<tail>{NAME})",
         "DIRECTED", "FILM", "PERSON"),
        (rf"^(?P<head>{GENERIC_FILM})\s+(?:(?:was|is|will be)\s+)?directed by\s+(?P<tail>.+?)"
         rf"(?=\s+and\s+written by|[!?]|$|\.(?=\s*$))",
         "DIRECTED", "FILM", "PERSON"),
        (rf"^(?P<head>{NAME})\s+(?:is\s+)?directed by\s+(?P<tail>.+?)"
         rf"(?=\s+and\s+written by|[!?]|$|\.(?=\s*$))",
         "DIRECTED", "FILM", "PERSON"),
        (rf"^(?P<head>{NAME})[,]?\s+(?:was\s+)?directed by\s+(?P<tail>{NAME})",
         "DIRECTED", "FILM", "PERSON"),
        (rf"^(?P<head>{NAME})[,]?\s+(?:was\s+)?written by\s+(?P<tail>{NAME})",
         "WROTE", "FILM", "PERSON"),
        (rf"^(?P<head>{NAME})[,]?\s+written and directed by\s+(?P<tail>{NAME})",
         "DIRECTED", "FILM", "PERSON"),
        (rf"^(?P<head>{NAME})[,]?\s+written and directed by\s+(?P<tail>{NAME})",
         "WROTE", "FILM", "PERSON"),
        (rf"^(?P<head>{NAME})\s+(?:is\s+)?directed by\s+{NAME}\s+and\s+written by\s+"
         rf"(?P<tail>.+?)(?=[!?]|$|\.(?=\s*$))",
         "WROTE", "FILM", "PERSON"),
        (rf"^(?P<head>{GENERIC_FILM})\s+(?:(?:was|is|will be)\s+)?directed by\s+{NAME}\s+"
         rf"and written by\s+(?P<tail>.+?)(?=[!?]|$|\.(?=\s*$))",
         "WROTE", "FILM", "PERSON"),
        (rf"^(?P<head>{NAME})\s+(?:is\s+)?written by\s+(?P<tail>.+?)(?=[!?]|$|\.(?=\s*$))",
         "WROTE", "FILM", "PERSON"),
        (rf"^(?P<head>{GENERIC_FILM})\s+(?:(?:was|is|will be)\s+)?written by\s+"
         rf"(?P<tail>.+?)(?=[!?]|$|\.(?=\s*$))",
         "WROTE", "FILM", "PERSON"),
        (rf"^(?P<head>{NAME})[,]?\s+(?:was\s+)?distributed by\s+(?P<tail>{ORG_REGEX})",
         "DISTRIBUTED_BY", "FILM", "ORG"),
        (rf"^(?P<head>{NAME})\s+(?:was|is|will be)\s+helmed by\s+(?P<tail>{NAME})",
         "DIRECTED", "FILM", "PERSON"),
        (rf"^(?P<head>{NAME})\s+directed\s+(?:the\s+(?:film|movie)\s+)?(?P<tail>{NAME})",
         "DIRECTED", "PERSON", "FILM"),
        (rf"^(?P<head>{NAME})\s+helmed\s+(?:the\s+(?:film|movie)\s+)?(?P<tail>{NAME})",
         "DIRECTED", "PERSON", "FILM"),
        (rf"^(?P<head>{NAME})\s+(?:wrote|co-wrote)\s+(?:the\s+(?:film|screenplay\s+for)\s+)?(?P<tail>{NAME})",
         "WROTE", "PERSON", "FILM"),
        (rf"^(?P<head>{NAME})\s+(?:was|is|will be)\s+written by\s+(?P<tail>{NAME})",
         "WROTE", "FILM", "PERSON"),
        (rf"^(?P<head>{NAME})\s+(?:was|is|will be)\s+made by\s+(?P<tail>{NAME})",
         "PRODUCED_BY", "FILM", "PERSON"),
        (rf"^(?P<head>{NAME})\s+(?:was|is|will be)\s+produced by\s+(?P<tail>{ORG_REGEX})",
         "PRODUCED_BY", "FILM", "ORG"),
        (rf"^(?P<head>{GENERIC_FILM})\s+(?:(?:was|is|will be)\s+)?produced by\s+(?P<tail>{ORG_REGEX})",
         "PRODUCED_BY", "FILM", "ORG"),
        (rf"^(?P<head>{ORG_REGEX})\s+(?:will\s+)?produce\s+(?P<tail>{NAME})",
         "PRODUCED_BY", "ORG", "FILM"),
        (rf"^(?P<head>{ORG_REGEX})\s+(?:is\s+)?(?:behind|making|producing)\s+(?P<tail>{NAME})",
         "PRODUCED_BY", "ORG", "FILM"),
        (rf"^(?P<head>{NAME})\s+(?:was|is|will be)\s+distributed by\s+(?P<tail>{ORG_REGEX})",
         "DISTRIBUTED_BY", "FILM", "ORG"),
        (rf"^(?P<head>{GENERIC_FILM})\s+(?:(?:was|is|will be)\s+)?distributed by\s+(?P<tail>{ORG_REGEX})",
         "DISTRIBUTED_BY", "FILM", "ORG"),
        (rf"^(?P<head>{ORG_REGEX})\s+(?:will\s+)?release\s+(?P<tail>{NAME})",
         "DISTRIBUTED_BY", "ORG", "FILM"),
        (rf"^(?P<head>{ORG_REGEX})\s+(?:will\s+)?(?:debut|premiere|launch)\s+(?P<tail>{NAME})",
         "DISTRIBUTED_BY", "ORG", "FILM"),
        (rf"^(?P<head>{NAME})\s+(?:will\s+)?stream\s+on\s+(?P<tail>{ORG_REGEX})",
         "DISTRIBUTED_BY", "FILM", "ORG"),
        (rf"^(?P<head>{NAME})\s+is\s+available\s+on\s+(?P<tail>{ORG_REGEX})",
         "DISTRIBUTED_BY", "FILM", "ORG"),
        (rf"^(?P<head>{NAME})\s+signed\b[^.!?]{{0,100}}\b(?:deal|contract)\s+with\s+(?P<tail>{ORG_REGEX})",
         "SIGNED_WITH", "PERSON", "ORG"),
        (rf"^(?P<head>{NAME})\s+(?:is\s+)?(?:part of|belongs to)\s+"
         rf"(?:the\s+)?(?P<tail>{FRANCHISE_REGEX})",
         "PART_OF_FRANCHISE", "FILM", "FRANCHISE"),
        (rf"^(?P<head>{NAME})\s+(?:is\s+)?(?:set in|takes place in)\s+"
         rf"(?:the\s+)?(?P<tail>{FRANCHISE_REGEX})",
         "PART_OF_FRANCHISE", "FILM", "FRANCHISE"),
        (rf"^(?P<head>{NAME})\s+(?:(?:officially|now|will|has)\s+)?"
         rf"(?:joins?|joined|joining)\s+(?:the\s+)?(?P<tail>{FRANCHISE_REGEX})",
         "JOINS_FRANCHISE", "PERSON", "FRANCHISE"),
        (rf"^(?P<head>{NAME})\s+(?:won|wins|received|was awarded)\s+(?:the\s+|a\s+|an\s+)?(?P<tail>{AWARD_REGEX})",
         "WON_AWARD", "PERSON", "AWARD"),
        (rf"^(?P<head>{NAME})\s+(?:was\s+)?nominated for\s+(?:the\s+|a\s+|an\s+)?(?P<tail>{AWARD_REGEX})",
         "NOMINATED_FOR", "PERSON", "AWARD"),
        (rf"^(?P<head>{NAME})\s+(?:earned|receives?)\s+(?:their|his|her|its|a|an|the|first|second|third|\w+'s)*"
         rf"\s*(?:\w+\s+)?(?:nomination|nominee)\s+for\s+(?:the\s+|a\s+|an\s+)?(?P<tail>{AWARD_REGEX})",
         "NOMINATED_FOR", "PERSON", "AWARD"),
        (rf"^(?P<head>{NAME})\s+(?:earned|received|gets?)\s+(?:(?:his|her|their)\s+)?"
         rf"(?:(?:first|second|third)\s+)?(?P<tail>{AWARD_REGEX})\s+nomination",
         "NOMINATED_FOR", "PERSON", "AWARD"),
        (rf"^(?:the\s+)?(?:film|movie|series)\s+(?P<head>{NAME})\s+"
         rf"(?:was|is|has been)\s+nominated\s+for\s+(?:an?\s+)?(?P<tail>{AWARD_REGEX})",
         "NOMINATED_FOR", "FILM", "AWARD"),
        (rf"^(?P<head>{NAME})\s+(?:was|has been|is)\s+replaced by\s+(?P<tail>{NAME}?)"
         rf"(?:\s+in\s+(?P<film>{NAME}))?(?=[.!?]|$)",
         "REPLACED_BY", "PERSON", "PERSON"),
        (rf"^(?P<head>{NAME})\s+(?:was|has been)\s+recast\s+with\s+(?P<tail>{NAME})",
         "REPLACED_BY", "PERSON", "PERSON"),
        (rf"^(?P<head>{ORG_REGEX})\s+(?:(?:was|is)\s+)?"
         rf"(?:owned by|acquired by|has been acquired by)\s+(?P<tail>{ORG_REGEX})",
         "OWNED_BY", "ORG", "ORG"),
        (rf"^[\"'“‘]?(?P<head>[^\"'“’]{{2,80}})[\"'”’]?\s+(?:is\s+)?acquired by\s+(?P<tail>{ORG_REGEX})",
         "DISTRIBUTED_BY", "FILM", "ORG"),
        (rf"^(?P<head>{NAME})\s+(?:will\s+)?(?:clash|compete|face off|go head to head)\s+"
         rf"(?:with|against)\s+(?P<tail>{NAME})",
         "BOX_OFFICE_RIVAL", "FILM", "FILM"),
        (rf"^[\"'“‘]?(?P<head>[^\"'“’]{{2,80}})[\"'”’]?\s+"
         rf"(?i:wins?|won)\s+(?:the\s+)?"
         rf"(?P<tail>(?i:{GENERIC_AWARD_REGEX.pattern[1:-1]}))",
         "WON_AWARD", "FILM", "AWARD"),
        (rf"^(?P<head>{NAME})\s+(?:đóng vai chính|tham gia diễn xuất|đóng vai)\s+"
         rf"(?:trong|ở)\s+(?P<tail>{NAME})",
         "STARRED_IN", "PERSON", "FILM"),
        (rf"^(?P<head>{NAME})\s+(?:tham gia|góp mặt)\s+(?:trong\s+)?"
         rf"(?:dàn diễn viên|vai diễn)\s+(?:của\s+)?(?P<tail>{NAME})",
         "STARRED_IN", "PERSON", "FILM"),
        (rf"^(?P<head>{NAME})\s+(?:đạo diễn|chỉ đạo)\s+(?:bộ phim\s+)?(?P<tail>{NAME})",
         "DIRECTED", "PERSON", "FILM"),
        (rf"^(?P<head>{NAME})\s+(?:được|bị)\s+(?P<tail>{NAME})\s+đạo diễn",
         "DIRECTED", "FILM", "PERSON"),
        (rf"^(?P<head>{NAME})\s+(?:được\s+)?sản xuất bởi\s+(?P<tail>{ORG_REGEX})",
         "PRODUCED_BY", "FILM", "ORG"),
        (rf"^(?P<head>{NAME})\s+(?:được\s+)?phát hành bởi\s+(?P<tail>{ORG_REGEX})",
         "DISTRIBUTED_BY", "FILM", "ORG"),
        (rf"^(?P<head>{NAME})\s+(?:được\s+)?chiếu trên\s+(?P<tail>{ORG_REGEX})",
         "DISTRIBUTED_BY", "FILM", "ORG"),
        (rf"^(?P<head>{NAME})\s+(?:ký|kí)\b[^.!?]{{0,100}}?"
         rf"(?:hợp đồng|thỏa thuận)\s+với\s+(?P<tail>{ORG_REGEX})",
         "SIGNED_WITH", "PERSON", "ORG"),
        (rf"^(?P<head>{NAME})\s+(?:là\s+)?(?:một phần của|thuộc)\s+"
         rf"(?:vũ trụ\s+)?(?P<tail>{FRANCHISE_REGEX})",
         "PART_OF_FRANCHISE", "FILM", "FRANCHISE"),
        (rf"^(?P<head>{NAME})\s+(?:đoạt|giành|nhận)\s+(?:được\s+)?(?:giải\s+)?(?P<tail>{AWARD_REGEX})",
         "WON_AWARD", "PERSON", "AWARD"),
        (rf"^(?P<head>{NAME})\s+(?:được\s+)?đề cử\s+(?:cho\s+)?(?P<tail>{AWARD_REGEX})",
         "NOMINATED_FOR", "PERSON", "AWARD"),
        (rf"^(?P<head>{NAME})\s+(?:nhận|giành)\s+(?:được\s+)?(?:đề cử|danh hiệu)\s+"
         rf"(?:cho\s+)?(?P<tail>{AWARD_REGEX})",
         "NOMINATED_FOR", "PERSON", "AWARD"),
    ]


PATTERNS = [(re.compile(pattern, re.IGNORECASE if head_type == "ORG" or tail_type == "ORG" else 0),
             relation, head_type, tail_type)
            for pattern, relation, head_type, tail_type in _patterns()]
INVERT_RELATION = {
    ("STARRED_IN", "FILM", "PERSON"),
    ("DIRECTED", "FILM", "PERSON"),
    ("WROTE", "FILM", "PERSON"),
    ("PRODUCED_BY", "ORG", "FILM"),
    ("DISTRIBUTED_BY", "ORG", "FILM"),
}
RIVAL_CONTEXT = re.compile(r"\b(box office|release date|phòng vé|ngày ra mắt)\b", re.IGNORECASE)


def _sentences(text):
    protected = ABBREVIATIONS.sub(lambda match: match.group(0)[:-1] + "<abbr>", text)
    protected = re.sub(r"\b([A-Z])\.(?=\s+[A-Z])", r"\1<abbr>", protected)
    for sentence in SENTENCE_SPLIT.split(protected.replace("\n", " ")):
        sentence = sentence.replace("<abbr>", ".").strip()
        if sentence:
            yield sentence


def _clean_name(value, entity_type):
    value = value.strip().strip("\"'“”‘’()[]{};,!?")
    if not re.search(r"\b(?:Jr|Sr|Mr|Mrs|Ms|Dr|Prof)\.$", value, re.IGNORECASE):
        value = value.rstrip(".")
    prefix = PREFIXES.get(entity_type)
    if prefix:
        value = prefix.sub("", value).strip()
    if entity_type == "PERSON":
        value = re.split(r"\s+(?:as|aka)\s+", value, maxsplit=1, flags=re.IGNORECASE)[0].strip()
        if re.search(r"[()\[\]]", value):
            return ""
    value = re.sub(r"\s+", " ", value)
    if not value or len(value) > 100:
        return ""
    words = re.findall(r"[^\W_]+(?:[-'][^\W_]+)*", value, flags=re.UNICODE)
    if entity_type == "PERSON":
        if (not words or len(words) > 6 or words[0].casefold() in GENERIC_LEADS
                or (len(words) == 1 and not value[0].isupper())
                or words[-1].casefold() in {"also", "were"}):
            return ""
    elif entity_type == "FILM":
        if not words or value.casefold() in {"the film", "the movie", "this film", "the series", "other"}:
            return ""
    return value


def _split_people(value):
    return [part.strip() for part in re.split(r"\s*,\s*|\s+(?:and|&)\s+", value) if part.strip()]


def _article_film_title(title):
    for match in QUOTED_TITLE.finditer(title):
        film = match.group("name").strip()
        context = title[:match.start()] + title[match.end():]
        if FILM_TITLE_CONTEXT.search(context) and len(film.split()) <= 8:
            return film
    return ""


def _is_generic_film(name):
    return re.sub(r"\s+", " ", name.casefold().strip(" '\"“”‘’.,:!?")) in GENERIC_FILMS


def _canonical(value, entity_type):
    if entity_type == "ORG":
        canonical = ORG_LOOKUP.get(value.casefold(), "")
        return canonical, ORG_TYPES.get(value.casefold(), "")
    if entity_type == "AWARD":
        canonical = AWARD_LOOKUP.get(value.casefold())
        if canonical:
            return canonical, "AWARD"
        if GENERIC_AWARD_REGEX.fullmatch(value.strip()):
            return value.strip(), "AWARD"
        return "", "AWARD"
    if entity_type == "FRANCHISE":
        return FRANCHISE_LOOKUP.get(value.casefold(), ""), "FRANCHISE"
    return value, entity_type


def extract_document(doc):
    relations = []
    seen = set()
    entity_map = {}

    source_text = doc.get("text", "")
    title = (doc.get("title") or "").strip()
    article_film = _article_film_title(title)
    evidence_sentences = list(_sentences(source_text))
    if title:
        evidence_sentences.insert(0, title)

    for sentence in evidence_sentences:
        sentence_relations = []
        for pattern, relation, head_type, tail_type in PATTERNS:
            match = pattern.search(sentence)
            if not match:
                continue
            if relation == "BOX_OFFICE_RIVAL" and not RIVAL_CONTEXT.search(sentence):
                continue

            raw_head, raw_tail = match.group("head"), match.group("tail")
            if (relation, head_type, tail_type) in INVERT_RELATION:
                raw_head, raw_tail = raw_tail, raw_head
                head_type, tail_type = tail_type, head_type
            if article_film:
                if head_type == "FILM" and _is_generic_film(raw_head):
                    raw_head = article_film
                if tail_type == "FILM" and _is_generic_film(raw_tail):
                    raw_tail = article_film
            heads = _split_people(raw_head) if head_type == "PERSON" else [raw_head]
            tails = _split_people(raw_tail) if tail_type == "PERSON" else [raw_tail]
            film = _clean_name(match.groupdict().get("film") or "", "FILM")
            certainty = "rumor" if HEDGE.search(sentence) else "confirmed"
            for raw_head in heads:
                for raw_tail in tails:
                    head = _clean_name(raw_head, head_type)
                    tail = _clean_name(raw_tail, tail_type)
                    if not head or not tail:
                        continue
                    head, resolved_head_type = _canonical(head, head_type)
                    tail, resolved_tail_type = _canonical(tail, tail_type)
                    if not head or not tail:
                        continue
                    attrs = {"film": film} if relation == "REPLACED_BY" and film else {}
                    key = (head, resolved_head_type, relation, tail, resolved_tail_type, sentence)
                    if key in seen:
                        continue
                    seen.add(key)
                    sentence_relations.append({
                        "head": head,
                        "head_type": resolved_head_type,
                        "relation": relation,
                        "tail": tail,
                        "tail_type": resolved_tail_type,
                        "evidence": sentence,
                        "certainty": certainty,
                        "attrs": attrs,
                    })

        relations.extend(sentence_relations)
        if len(relations) >= 25:
            relations = relations[:25]
            break

    cast_by_evidence_film = {}
    for relation in relations:
        if relation["relation"] == "STARRED_IN" and relation["certainty"] == "confirmed":
            cast_by_evidence_film.setdefault(
                (relation["evidence"], relation["tail"]), set()
            ).add(relation["head"])

    co_star_relations = []
    for (evidence, film), people in cast_by_evidence_film.items():
        names = sorted(people)
        for index, head in enumerate(names):
            for tail in names[index + 1:]:
                co_star_relations.append({
                    "head": head,
                    "head_type": "PERSON",
                    "relation": "CO_STARRED_WITH",
                    "tail": tail,
                    "tail_type": "PERSON",
                    "evidence": evidence,
                    "certainty": "confirmed",
                    "attrs": {"film": film},
                })
    relations.extend(co_star_relations[:100])

    people_by_sentence = {}
    for relation in relations:
        for side in ("head", "tail"):
            if relation[f"{side}_type"] == "PERSON":
                people_by_sentence.setdefault(relation["evidence"], set()).add(relation[side])
    co_mention_relations = []
    co_mention_seen = set()
    for evidence, people in people_by_sentence.items():
        names = sorted(people)
        for index, head in enumerate(names):
            for tail in names[index + 1:]:
                key = (head, tail, evidence)
                if key in co_mention_seen:
                    continue
                co_mention_seen.add(key)
                co_mention_relations.append({
                    "head": head,
                    "head_type": "PERSON",
                    "relation": "CO_MENTIONED_WITH",
                    "tail": tail,
                    "tail_type": "PERSON",
                    "evidence": evidence,
                    "certainty": "confirmed",
                    "attrs": {},
                })
                if len(co_mention_relations) >= 100:
                    break
            if len(co_mention_relations) >= 100:
                break
        if len(co_mention_relations) >= 100:
            break
    relations.extend(co_mention_relations)

    for relation in relations:
        for side in ("head", "tail"):
            key = (relation[side], relation[f"{side}_type"])
            entity_map[key] = {"name": key[0], "type": key[1], "aliases": []}

    return {"entities": list(entity_map.values()), "relations": relations}


def main():
    parser = argparse.ArgumentParser(description="Trích xuất quan hệ phim ảnh bằng luật.")
    parser.add_argument("--limit", type=int, default=None, help="chỉ xử lý N bài đầu tiên")
    parser.add_argument("--shuffle", action="store_true", help="xáo trộn bài chưa xử lý trước khi áp dụng --limit")
    parser.add_argument("--reset", action="store_true", help="xóa kết quả cũ trước khi trích xuất lại")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 0:
        parser.error("--limit must be zero or greater")

    docs = [json.loads(line) for line in DOCS.open(encoding="utf-8") if line.strip()]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if args.reset:
        OUT.write_text("", encoding="utf-8")

    done = set()
    if OUT.exists():
        with OUT.open(encoding="utf-8") as existing:
            for line in existing:
                if not line.strip():
                    continue
                record = json.loads(line)
                if record.get("extractor") != EXTRACTOR:
                    raise SystemExit(
                        f"{OUT} đang chứa kết quả từ bộ trích xuất cũ. "
                        "Dùng --reset nếu muốn tạo lại kết quả bằng luật hiện tại."
                    )
                done.add(record["doc_id"])

    todo = [doc for doc in docs if doc["doc_id"] not in done]
    if args.shuffle:
        random.shuffle(todo)
    if args.limit is not None:
        todo = todo[:args.limit]
    print(f"{len(docs)} articles | already done {len(done)} | to process {len(todo)} | extractor={EXTRACTOR}")

    with OUT.open("a", encoding="utf-8") as output:
        for doc in tqdm(todo, desc="extract"):
            result = extract_document(doc)
            output.write(json.dumps({
                "doc_id": doc["doc_id"],
                "url": doc["url"],
                "source": doc["source"],
                "lang": doc["lang"],
                "published": doc.get("published"),
                "extractor": EXTRACTOR,
                "entities": result["entities"],
                "relations": result["relations"],
            }, ensure_ascii=False) + "\n")
            output.flush()


if __name__ == "__main__":
    main()
