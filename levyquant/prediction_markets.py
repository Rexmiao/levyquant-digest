"""Read published Fed-decision odds from Kalshi and Polymarket public APIs.

This module only reads the prices that traders set on each venue; it makes no
forecast of its own. Each outcome's probability is the venue's own quote: the
midpoint of the best bid and ask when the spread is narrow, otherwise the last
trade. Any network, size or format problem drops that venue silently, and the
briefing is rendered without the block when neither venue is usable. No
account, key or cookie is used.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import re
from urllib.parse import quote
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

KALSHI_API = "https://api.elections.kalshi.com/trade-api/v2"
KALSHI_SERIES = "KXFEDDECISION"
KALSHI_PAGE = "https://kalshi.com/markets/kxfeddecision"
POLYMARKET_API = "https://gamma-api.polymarket.com/events?tag_slug=fed&closed=false&limit=50"  # >50 returns HTTP 406
POLYMARKET_PAGE = "https://polymarket.com/event/"
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
MAX_SPREAD = 0.10
MAX_MEETINGS = 2
USER_AGENT = "LevyQuantNews/1.0 (public market-odds reader)"
OUTCOMES = ("cut_gt25", "cut25", "hold", "hike25", "hike_gt25")
_KALSHI_SUFFIX = {"C26": "cut_gt25", "C25": "cut25", "H0": "hold", "H25": "hike25", "H26": "hike_gt25"}
_POLYMARKET_LABEL = {"50+ bps decrease": "cut_gt25", "25 bps decrease": "cut25", "no change": "hold",
                     "25 bps increase": "hike25", "50+ bps increase": "hike_gt25"}
_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august",
           "september", "october", "november", "december")
_SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,200}")
_NEW_YORK = ZoneInfo("America/New_York")


def _get_json(url: str, timeout: float):
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(request, timeout=timeout) as response:
        raw = response.read(MAX_RESPONSE_BYTES + 1)
    if len(raw) > MAX_RESPONSE_BYTES:
        raise ValueError("response too large")
    return json.loads(raw)


def _instant(value) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        moment = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    except ValueError:
        return None
    return moment if moment.utcoffset() is not None else None


def _price(value) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if 0.0 <= number <= 1.0 else None


def quote_probability(bid, ask, last) -> float | None:
    """Venue quote: narrow bid/ask midpoint, else last trade, else unknown."""
    bid, ask, last = _price(bid), _price(ask), _price(last)
    if bid is not None and ask is not None and ask >= bid and ask - bid <= MAX_SPREAD and ask > 0:
        return round((bid + ask) / 2, 4)
    return last


def _kalshi_meetings(fetch, now: datetime, timeout: float) -> list[dict]:
    events = fetch(f"{KALSHI_API}/events?series_ticker={KALSHI_SERIES}&status=open&limit=20", timeout).get("events")
    meetings = []
    for event in events if isinstance(events, list) else []:
        if not isinstance(event, dict):
            continue
        ticker, strike = event.get("event_ticker"), _instant(event.get("strike_date"))
        if not isinstance(ticker, str) or not re.fullmatch(r"KXFEDDECISION-[0-9A-Z]{4,8}", ticker) or not strike or strike <= now:
            continue
        markets = fetch(f"{KALSHI_API}/markets?event_ticker={quote(ticker)}", timeout).get("markets")
        odds = {}
        for market in markets if isinstance(markets, list) else []:
            if not isinstance(market, dict) or market.get("status") not in ("active", "open"):
                continue
            key = _KALSHI_SUFFIX.get(str(market.get("ticker", "")).rsplit("-", 1)[-1])
            if key:
                odds[key] = quote_probability(market.get("yes_bid_dollars"), market.get("yes_ask_dollars"),
                                              market.get("last_price_dollars"))
        if any(value is not None for value in odds.values()):
            meetings.append({"meeting": strike, "odds": odds})
    meetings.sort(key=lambda item: item["meeting"])
    return meetings[:MAX_MEETINGS]


def _polymarket_events(fetch, timeout: float) -> list[dict]:
    events = fetch(POLYMARKET_API, timeout)
    found = []
    for event in events if isinstance(events, list) else []:
        if not isinstance(event, dict):
            continue
        title, slug, end = str(event.get("title", "")), event.get("slug"), _instant(event.get("endDate"))
        match = re.fullmatch(r"Fed decision in ([A-Za-z]+)\??", title.strip(), re.I)
        if not match or match.group(1).lower() not in _MONTHS or not isinstance(slug, str) or not _SLUG.fullmatch(slug) or not end:
            continue
        odds = {}
        for market in event.get("markets") if isinstance(event.get("markets"), list) else []:
            if not isinstance(market, dict) or market.get("closed") is True:
                continue
            key = _POLYMARKET_LABEL.get(str(market.get("groupItemTitle", "")).strip().lower())
            if key:
                odds[key] = quote_probability(market.get("bestBid"), market.get("bestAsk"), market.get("lastTradePrice"))
        if any(value is not None for value in odds.values()):
            found.append({"month": _MONTHS.index(match.group(1).lower()) + 1, "end": end, "slug": slug, "odds": odds})
    return found


def collect_fed_odds(*, now: datetime | None = None, timeout: float = 15, fetch=None) -> dict | None:
    """Return a renderer-ready snapshot, or None when no venue is usable."""
    now = now or datetime.now(timezone.utc)
    fetch = fetch or _get_json
    try:
        kalshi = _kalshi_meetings(fetch, now, timeout)
    except Exception:  # noqa: BLE001 - a venue failure only removes that venue
        kalshi = []
    try:
        polymarket = _polymarket_events(fetch, timeout)
    except Exception:  # noqa: BLE001
        polymarket = []
    if not kalshi:
        # Without Kalshi's meeting dates, only date-unambiguous Polymarket events
        # (ending after now) are shown, keyed by their own end date.
        meetings = [{"meeting": event["end"], "odds": {}} for event in sorted(polymarket, key=lambda e: e["end"])
                    if event["end"] > now][:MAX_MEETINGS]
    else:
        meetings = kalshi
    rows = []
    for meeting in meetings:
        when = meeting["meeting"]
        poly = next((event for event in polymarket
                     if timedelta(0) <= event["end"] - when <= timedelta(days=2)
                     and event["month"] == when.astimezone(_NEW_YORK).month), None)
        outcomes = [{"key": key, "kalshi": meeting["odds"].get(key), "polymarket": poly["odds"].get(key) if poly else None}
                    for key in OUTCOMES]
        if not any(row["kalshi"] is not None or row["polymarket"] is not None for row in outcomes):
            continue
        rows.append({"meeting_date": when.astimezone(_NEW_YORK).date().isoformat(),
                     "kalshi_url": KALSHI_PAGE if meeting["odds"] else "",
                     "polymarket_url": POLYMARKET_PAGE + poly["slug"] if poly else "",
                     "outcomes": outcomes})
    if not rows:
        return None
    return {"as_of": now.isoformat(), "meetings": rows}
