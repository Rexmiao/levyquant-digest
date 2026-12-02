"""Research column: research index entries, earnings/catalyst calendar, industry headlines.

Everything here is deterministic. No model text enters the column: research
entries are copied from the public ``docs/research/index.json`` files of Alpha
Lab and Equity Research (published or candidate, last 7 days, each linking to a
GitHub document), dates come only from an official filing record or appear
literally in a company's own announcement, and headlines are shown as published.

The column is private-preview only. Official sends include it only when the
``COVERAGE_RESEARCH_SEND`` variable is ``true`` (default off). Rendered HTML is
wrapped in fixed markers so an admin "publish" of a preview can remove it.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date as CalendarDate, datetime, timedelta, timezone
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from .editor_picks import url_key
from .feeds import _fetch_source as fetch_feed, collect_sources

SEND_VARIABLE = "COVERAGE_RESEARCH_SEND"
INDEX_USER_AGENT = "LevyQuantNews/1.0 (public research index reader)"
INDEX_MAX_BYTES = 1024 * 1024
RESEARCH_STATUSES = ("published", "candidate")
HTML_START = "<!--coverage-research:start-->"
HTML_END = "<!--coverage-research:end-->"
TEXT_START = "[coverage-research:start]"
TEXT_END = "[coverage-research:end]"
SEC_USER_AGENT = "LevyQuantNews/1.0 (public filing calendar reader)"
SEC_MAX_BYTES = 4 * 1024 * 1024
NEW_YORK = ZoneInfo("America/New_York")
KINDS = ("earnings", "sector", "thesis_update", "catalyst")
FILING_FORMS = {
    "8-K/2.02": ("Results announced (8-K Item 2.02)", "公布业绩（8-K 第 2.02 项）"),
    "10-Q": ("Quarterly report filed (10-Q)", "提交季报（10-Q）"),
    "10-K": ("Annual report filed (10-K)", "提交年报（10-K）"),
    "6-K": ("Foreign-issuer report filed (6-K)", "提交外国发行人报告（6-K）"),
    "20-F": ("Annual report filed (20-F)", "提交年报（20-F）"),
}
_MONTHS = {name: number for number, names in enumerate((
    ("january", "jan"), ("february", "feb"), ("march", "mar"), ("april", "apr"), ("may",),
    ("june", "jun"), ("july", "jul"), ("august", "aug"), ("september", "sep", "sept"),
    ("october", "oct"), ("november", "nov"), ("december", "dec")), start=1) for name in names}
_DATE = re.compile(
    r"\b(?:(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day,\s+)?"
    r"(January|February|March|April|May|June|July|August|September|October|November|December|"
    r"Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec)\.?\s+(\d{1,2}),\s+(\d{4})\b")
_ANNOUNCEMENT = re.compile(
    r"\b(?:to\s+(?:announce|report|release|host|hold|present|webcast)|sets?\s+(?:date|conference\s+call)|"
    r"upcoming\s+event|conference\s+call|investor\s+(?:day|conference)s?|participation\s+in)\b", re.I)
_ANNOUNCEMENT_TOPIC = re.compile(
    r"\b(?:results|earnings|financial\s+community|conference\s+call|investor\s+(?:day|conference)s?)\b", re.I)
_ADVERTISING = re.compile(r"\s*(?:sponsored|advertisement|partner content|promoted)\b", re.I)
_TICKER = re.compile(r"[A-Z]{1,10}")
_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class CoverageResearchError(ValueError):
    pass


def send_enabled(environment: dict) -> bool:
    return str(environment.get(SEND_VARIABLE, "")).strip().lower() == "true"


def column_enabled(config: dict, mode: str, environment: dict) -> bool:
    """Previews show the column when configured; sends need the explicit switch."""
    if config.get("coverage_research") is not True:
        return False
    return mode != "send" or send_enabled(environment)


def read_settings(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict) or value.get("schema_version") != 1:
        raise CoverageResearchError("Coverage research settings are invalid")
    tickers = value.get("tickers")
    if not isinstance(tickers, list) or not tickers:
        raise CoverageResearchError("Coverage research tickers are missing")
    for row in tickers:
        if (not isinstance(row, dict) or not isinstance(row.get("ticker"), str) or not _TICKER.fullmatch(row["ticker"])
                or not isinstance(row.get("patterns"), list) or not row["patterns"]
                or not (row.get("cik") is None or (type(row.get("cik")) is int and row["cik"] > 0))):
            raise CoverageResearchError("Coverage research ticker settings are invalid")
    for name in ("filing_lookback_days", "announcement_lookback_days", "research_lookback_days",
                 "max_industry_items", "max_research_items"):
        number = value.get(name)
        if type(number) is not int or not 1 <= number <= 120:
            raise CoverageResearchError(f"Invalid coverage research {name}")
    return value


def parse_text_date(text: str) -> list[str]:
    """Return ISO dates written in full (month, day and year) in ``text``."""
    result = []
    for month, day, year in _DATE.findall(text or ""):
        try:
            result.append(CalendarDate(int(year), _MONTHS[month.lower()], int(day)).isoformat())
        except ValueError:
            continue
    return result


def _clean(value: object, limit: int) -> str:
    if not isinstance(value, str):
        return ""
    text = " ".join(value.split())
    return "" if _CONTROL.search(text) or len(text) > limit else text


def _https(value: object) -> str:
    from .render import _safe_url
    url = _safe_url(value)
    return url if url.lower().startswith("https://") else ""


# --- Calendar -----------------------------------------------------------------

def _fetch_sec(cik: int, timeout: float) -> dict:
    request = Request(f"https://data.sec.gov/submissions/CIK{cik:010d}.json",
                      headers={"User-Agent": SEC_USER_AGENT, "Accept": "application/json"})
    with urlopen(request, timeout=timeout) as response:
        body = response.read(SEC_MAX_BYTES + 1)
    if len(body) > SEC_MAX_BYTES:
        raise CoverageResearchError("SEC record too large")
    value = json.loads(body)
    if not isinstance(value, dict):
        raise CoverageResearchError("SEC record is not an object")
    return value


def filing_events(record: dict, ticker: str, cik: int, *, today: CalendarDate, lookback_days: int) -> list[dict]:
    """Results-related filings within the lookback window from an EDGAR submissions record."""
    recent = (record.get("filings") or {}).get("recent") if isinstance(record.get("filings"), dict) else None
    if not isinstance(recent, dict):
        raise CoverageResearchError("SEC record has no recent filings")
    columns = [recent.get(key) for key in ("form", "filingDate", "items", "accessionNumber", "primaryDocument")]
    if not all(isinstance(column, list) for column in columns):
        raise CoverageResearchError("SEC record columns are missing")
    earliest = today - timedelta(days=lookback_days)
    events = []
    for form, filed, items, accession, document in zip(*columns):
        if not all(isinstance(value, str) for value in (form, filed, accession, document)):
            continue
        try:
            filed_on = CalendarDate.fromisoformat(filed)
        except ValueError:
            continue
        if not earliest <= filed_on <= today:
            continue
        key = form
        if form == "8-K":
            if "2.02" not in str(items or "").split(","):
                continue
            key = "8-K/2.02"
        if key not in FILING_FORMS or not re.fullmatch(r"[0-9-]{10,25}", accession):
            continue
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,120}", document):
            continue
        english, chinese = FILING_FORMS[key]
        events.append({"ticker": ticker, "kind": "filed", "date": filed, "label_en": english, "label_zh": chinese,
                       "source": "SEC EDGAR",
                       "url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-', '')}/{document}"})
    return events


def announcement_events(articles: list[dict], ticker_by_source: dict[str, str], *, today: CalendarDate) -> list[dict]:
    """Future dates written in a company's own results/event announcement."""
    events = []
    for article in articles:
        ticker = ticker_by_source.get(article.get("source_id"))
        title = _clean(article.get("title"), 400)
        if not ticker or not title or not _ANNOUNCEMENT.search(title):
            continue
        text = title + " " + _clean(article.get("summary"), 4000)
        if not _ANNOUNCEMENT_TOPIC.search(text):
            continue
        dates = [day for day in parse_text_date(title) or parse_text_date(text) if day >= today.isoformat()]
        url = _https(article.get("url"))
        if not dates or not url:
            continue
        events.append({"ticker": ticker, "kind": "upcoming", "date": min(dates), "label_en": title,
                       "label_zh": title, "source": _clean(article.get("source"), 120) or ticker, "url": url})
    return events


# --- Industry headlines -----------------------------------------------------------

def _patterns(settings: dict) -> tuple[list[tuple[str, re.Pattern]], re.Pattern | None]:
    def compile_many(words):
        parts = []
        for word in words:
            if not isinstance(word, str) or not word.strip():
                raise CoverageResearchError("Coverage research patterns are invalid")
            # Latin words need word boundaries; CJK terms match as substrings.
            parts.append(rf"(?<![A-Za-z0-9]){word}(?![A-Za-z0-9])" if re.match(r"[A-Za-z]", word) else word)
        return parts
    tickers = []
    for row in settings["tickers"]:
        words = compile_many(row["patterns"])
        # All-caps patterns (AMD, HBM) stay case-sensitive; names ignore case.
        tickers.append((row["ticker"], re.compile("|".join(
            [w for w, raw in zip(words, row["patterns"]) if raw.isupper()] +
            [f"(?i:{w})" for w, raw in zip(words, row["patterns"]) if not raw.isupper()]))))
    sector_words = settings.get("sector_patterns") or []
    sector = None
    if sector_words:
        words = compile_many(sector_words)
        sector = re.compile("|".join(w if raw.isupper() else f"(?i:{w})" for w, raw in zip(words, sector_words)))
    return tickers, sector


def industry_items(articles: list[dict], settings: dict) -> list[dict]:
    tickers, sector = _patterns(settings)
    seen, chosen = set(), []
    for article in articles:
        title = _clean(article.get("title"), 400)
        url = _safe(article.get("url"))
        published = article.get("published_at")
        # The same article often arrives from two feeds with different tracking
        # queries (WSJ ?mod=...), so compare links without query or fragment.
        key = url_key(url) if url else ""
        if not title or not url or key in seen or not isinstance(published, str) or _ADVERTISING.match(title):
            continue
        tags = [ticker for ticker, pattern in tickers if pattern.search(title)]
        if not tags and not (sector and sector.search(title)):
            continue
        seen.add(key)
        chosen.append({"title": title, "source": _clean(article.get("source"), 120) or "Source",
                       "published_at": published, "url": url, "tickers": tags})
    chosen.sort(key=lambda item: item["published_at"], reverse=True)
    return chosen[:settings["max_industry_items"]]


def _safe(value: object) -> str:
    from .render import _safe_url
    return _safe_url(value)


# --- Research index entries (Alpha Lab, Equity Research) ---------------------------

def _fetch_index(url: str, timeout: float) -> dict:
    request = Request(url, headers={"User-Agent": INDEX_USER_AGENT, "Accept": "application/json"})
    with urlopen(request, timeout=timeout) as response:
        body = response.read(INDEX_MAX_BYTES + 1)
    if len(body) > INDEX_MAX_BYTES:
        raise CoverageResearchError("research index too large")
    value = json.loads(body.decode("utf-8-sig"))
    if not isinstance(value, dict):
        raise CoverageResearchError("research index is not an object")
    return value


def _github_url(value: object) -> str:
    url = _https(value)
    return url if re.match(r"https://github\.com/Rexmiao/[A-Za-z0-9._-]+/", url) else ""


def _levyquant_url(value: object) -> str:
    """An https page on levyquant.ai or one of its subdomains (reader-facing link)."""
    from urllib.parse import urlsplit
    url = _https(value)
    host = (urlsplit(url).hostname or "").lower() if url else ""
    return url if host == "levyquant.ai" or host.endswith(".levyquant.ai") else ""


def validate_index_entry(entry: object) -> dict | None:
    """Return a clean entry; None for statuses that are not shown; raise when malformed."""
    if not isinstance(entry, dict):
        raise CoverageResearchError("index entry")
    if entry.get("status") not in RESEARCH_STATUSES:
        return None
    clean = {"status": entry["status"]}
    identifier = entry.get("id")
    if not isinstance(identifier, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", identifier):
        raise CoverageResearchError("index entry id")
    clean["id"] = identifier
    day = entry.get("date")
    if not isinstance(day, str) or not _ISO_DATE.fullmatch(day):
        raise CoverageResearchError("index entry date")
    CalendarDate.fromisoformat(day)
    clean["date"] = day
    for field, limit in (("title_en", 200), ("title_zh", 200), ("summary_en", 1500), ("summary_zh", 1500)):
        text = _clean(entry.get(field), limit)
        if not text:
            raise CoverageResearchError(f"index entry {field}")
        clean[field] = text
    clean["url"] = _github_url(entry.get("url"))
    if not clean["url"]:
        raise CoverageResearchError("index entry url must be a GitHub document")
    clean["page"] = _https(entry.get("page"))
    # Readers follow the Lévy Quant site page when the index gives one; the
    # GitHub source document (required above) remains the fallback.
    clean["link"] = _levyquant_url(entry.get("site_url")) or clean["url"]
    # The English copy links to the English page when the index provides one.
    clean["link_en"] = _levyquant_url(entry.get("site_url_en")) or clean["link"]
    return clean


def load_indexes(indexes: list[dict], *, today: CalendarDate, lookback_days: int, limit: int,
                 timeout: float) -> dict:
    """Merge recent published/candidate entries from every readable research index."""
    earliest = (today - timedelta(days=lookback_days - 1)).isoformat()
    # One day of slack: index dates may be written in another time zone.
    latest = (today + timedelta(days=1)).isoformat()
    entries: dict[str, dict] = {}
    catalogs, gaps, rejected = [], [], 0
    for index in indexes:
        try:
            document = _fetch_index(index["url"], timeout)
            if (not re.fullmatch(r"[a-z0-9-]+-research-index/1", str(document.get("schema", "")))
                    or not isinstance(document.get("entries"), list)):
                raise CoverageResearchError("research index schema")
        except Exception:
            if not index.get("optional"):
                gaps.append(index["name"])
            continue
        catalog = _github_url(index.get("catalog_url")) or _levyquant_url(index.get("catalog_url"))
        if catalog:
            catalogs.append({"name": index["name"], "url": catalog})
        for raw in document["entries"]:
            try:
                entry = validate_index_entry(raw)
            except (CoverageResearchError, ValueError):
                rejected += 1
                continue
            if entry is None or not earliest <= entry["date"] <= latest:
                continue
            entry["project"] = index["name"]
            previous = entries.get(entry["id"])
            if previous is None or entry["date"] > previous["date"]:
                entries[entry["id"]] = entry
    items = sorted(entries.values(), key=lambda entry: (entry["date"], entry["id"]), reverse=True)[:limit]
    return {"items": items, "catalogs": catalogs, "rejected": rejected, "gaps": gaps}


# --- Snapshot ------------------------------------------------------------------

def collect(settings: dict, *, now: datetime, collected_articles: list[dict],
            timeout: float = 20, preview: bool = True) -> dict:
    """Build the column snapshot. Source failures become gaps, never exceptions."""
    today = now.astimezone(NEW_YORK).date()
    gaps: list[str] = []
    calendar: list[dict] = []

    companies = [row for row in settings["tickers"] if row.get("cik")]
    def sec(row):
        return row, _fetch_sec(row["cik"], timeout)
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(sec, row) for row in companies]
        for future, row in zip(futures, companies):
            try:
                _, record = future.result()
                calendar.extend(filing_events(record, row["ticker"], row["cik"], today=today,
                                              lookback_days=settings["filing_lookback_days"]))
            except Exception:
                gaps.append(f"SEC EDGAR ({row['ticker']})")

    # Announcements are read without a publication-date window: some IR feeds use
    # unparseable dates, and only a future date written in the title counts anyway.
    ir_feeds = [{**feed, "section": "company"} for feed in settings.get("ir_feeds", [])]
    ir_articles: list[dict] = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(fetch_feed, feed, int(timeout)) for feed in ir_feeds]
        for future, feed in zip(futures, ir_feeds):
            try:
                entries = future.result()
                if not entries:
                    raise CoverageResearchError("empty feed")
                ir_articles.extend(entries)
            except Exception:
                gaps.append(feed["name"])
    source_ids = {feed["id"]: feed["ticker"] for feed in settings.get("ir_feeds", [])}
    calendar.extend(announcement_events(ir_articles, source_ids, today=today))

    industry_feeds = [{**feed, "section": "company"} for feed in settings.get("industry_feeds", [])]
    extra: list[dict] = []
    if industry_feeds:
        reports = []
        try:
            extra, _ = collect_sources(industry_feeds, since=now - timedelta(hours=48), until=now,
                                       timeout=int(timeout), max_per_source=60, diagnostics=reports)
            gaps.extend(report["name"] for report in reports if report.get("status") not in ("ok", "no_new_items"))
        except Exception:
            gaps.extend(feed["name"] for feed in industry_feeds)
    industry = industry_items(list(collected_articles) + extra, settings)

    research = load_indexes(settings.get("research_indexes", []), today=today,
                            lookback_days=settings["research_lookback_days"],
                            limit=settings["max_research_items"], timeout=timeout)
    gaps.extend(research.pop("gaps"))

    unique = {(event["ticker"], event["date"], event["label_en"]): event for event in calendar}
    upcoming = sorted((e for e in unique.values() if e["kind"] == "upcoming"), key=lambda e: (e["date"], e["ticker"]))
    filed = sorted((e for e in unique.values() if e["kind"] == "filed"), key=lambda e: (e["date"], e["ticker"]), reverse=True)
    return {"as_of": now.astimezone(timezone.utc).isoformat(), "preview": preview,
            "tickers": [row["ticker"] for row in settings["tickers"]],
            "filing_lookback_days": settings["filing_lookback_days"],
            "research_lookback_days": settings["research_lookback_days"],
            "calendar": upcoming + filed, "industry": industry, "research": research,
            "gaps": sorted(set(gaps))}


def strip(html: str, text: str) -> tuple[str, str]:
    """Remove a marked column from a rendered edition (admin publish of a preview)."""
    html = re.sub(re.escape(HTML_START) + r".*?" + re.escape(HTML_END), "", html, flags=re.S)
    text = re.sub(r"\n?" + re.escape(TEXT_START) + r".*?" + re.escape(TEXT_END) + r"\n?", "\n", text, flags=re.S)
    return html, text
