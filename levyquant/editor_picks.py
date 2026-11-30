"""Editor's picks: news links the operator adds in the admin backend.

Each pick appears once, in the next formal edition (or expires unused after
48 hours). Its text is only what can be verified: the page's own title and
public description (Open Graph / meta tags), read by the server. When a page
cannot be read, the operator supplies a title and the item is headline-only.
The operator's note is shown as clearly labelled editorial text. Nothing here
is written by a model.

Picks are stored encrypted at ``picks/editor.json`` with a revision (CAS), the
single source of truth.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from html import unescape
from html.parser import HTMLParser
import ipaddress
import re
import secrets
import socket
import unicodedata
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .state_store import StateConflict, StateError

PICKS_PATH = "picks/editor.json"
PICK_TTL = timedelta(hours=48)
MAX_PER_EDITION = 5
MAX_STORED = 200
MAX_PAGE_BYTES = 1024 * 1024
FETCH_TIMEOUT = 10
MAX_REDIRECTS = 4
USER_AGENT = "Mozilla/5.0 (compatible; LevyQuantNews/1.0; editor link reader)"
HEADLINE_ONLY_EN = "Headline only; open the original source for details."
HEADLINE_ONLY_ZH = "仅含标题；请打开原始来源了解详情。"


class PickError(ValueError):
    """Fixed code, never the rejected value."""
    def __init__(self, code: str = "invalid_pick"):
        super().__init__(code)
        self.code = code


def _clean(value, limit: int) -> str:
    if not isinstance(value, str):
        return ""
    value = "".join(" " if unicodedata.category(char) in {"Cc", "Cf", "Zl", "Zp"} else char for char in unescape(value))
    value = " ".join(value.split())
    return value if len(value) <= limit else value[:limit - 1].rstrip() + "…"


def _text(value, limit: int) -> str:
    if value is None:
        return ""
    if not isinstance(value, str) or any(unicodedata.category(char) in {"Cc", "Cf", "Cs"} for char in value):
        raise PickError()
    value = " ".join(value.split())
    if len(value) > limit:
        raise PickError()
    return value


# --- Safe page reader --------------------------------------------------------------

def _public_host(host: str) -> None:
    """Reject anything that is not a public internet address (SSRF guard)."""
    if not host or host.lower() in ("localhost",) or host.lower().endswith((".local", ".internal", ".localhost")):
        raise PickError("url_not_public")
    try:
        infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    except OSError:
        raise PickError("page_unreachable") from None
    for info in infos:
        address = ipaddress.ip_address(info[4][0].split("%")[0])
        if (address.is_private or address.is_loopback or address.is_link_local or address.is_multicast
                or address.is_reserved or address.is_unspecified or not address.is_global):
            raise PickError("url_not_public")


def validate_url(value) -> str:
    if not isinstance(value, str) or len(value) > 1000 or any(char.isspace() for char in value.strip()):
        raise PickError("invalid_url")
    url = value.strip()
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise PickError("invalid_url") from None
    if (parts.scheme != "https" or not parts.hostname or parts.username or parts.password
            or port not in (None, 443) or "\\" in url or any(ord(char) < 32 for char in url)):
        raise PickError("invalid_url")
    return urlunsplit(("https", parts.netloc.lower(), parts.path or "/", parts.query, ""))


class _Redirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = validate_url(urljoin(req.full_url, newurl))
        _public_host(urlsplit(target).hostname)
        return super().redirect_request(req, fp, code, msg, headers, target)


class _MetaParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta: dict[str, str] = {}
        self.title, self._in_title, self.done = "", False, False

    def handle_starttag(self, tag, attrs):
        values = {key.lower(): value or "" for key, value in attrs}
        if tag == "meta":
            key = (values.get("property") or values.get("name") or "").lower()
            if key and "content" in values and key not in self.meta:
                self.meta[key] = values["content"]
        elif tag == "title" and not self.title:
            self._in_title = True
        elif tag == "body":
            self.done = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def parse_meta(html: str) -> dict:
    parser = _MetaParser()
    try:
        parser.feed(html[:MAX_PAGE_BYTES])
    except Exception:  # noqa: BLE001 - malformed pages give whatever was parsed
        pass
    meta = parser.meta
    title = _clean(meta.get("og:title") or meta.get("twitter:title") or parser.title, 300)
    description = _clean(meta.get("og:description") or meta.get("description") or meta.get("twitter:description"), 1000)
    return {"title": title, "description": description, "site_name": _clean(meta.get("og:site_name"), 120),
            "published_at": _clean(meta.get("article:published_time"), 40)}


def fetch_page(url: str, *, opener=None, resolve=True) -> dict:
    """Read a public https page's title and description; never runs scripts."""
    url = validate_url(url)
    if resolve:
        _public_host(urlsplit(url).hostname)
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml",
                                    "Accept-Language": "en-US,en;q=0.8,zh-CN;q=0.6"})
    opener = opener or build_opener(_Redirects())
    try:
        with opener.open(request, timeout=FETCH_TIMEOUT) as response:
            final = validate_url(response.geturl())
            kind = (response.headers.get("Content-Type") or "").lower()
            if "html" not in kind:
                raise PickError("not_a_web_page")
            body = response.read(MAX_PAGE_BYTES + 1)[:MAX_PAGE_BYTES]
            charset = response.headers.get_content_charset() or "utf-8"
    except PickError:
        raise
    except HTTPError as error:
        raise PickError("page_blocked" if error.code in (401, 402, 403, 451) else "page_unreachable") from None
    except Exception:  # noqa: BLE001 - network, TLS, timeouts
        raise PickError("page_unreachable") from None
    try:
        html = body.decode(charset, "replace")
    except LookupError:
        html = body.decode("utf-8", "replace")
    meta = parse_meta(html)
    if not meta["title"]:
        raise PickError("no_title")
    site = meta["site_name"] or urlsplit(final).hostname.removeprefix("www.")
    return {"url": final, **meta, "site_name": site}


# --- Store -------------------------------------------------------------------------

def _empty() -> dict:
    return {"revision": 0, "picks": []}


def status_of(pick: dict, now: datetime) -> str:
    if pick.get("used_on"):
        return "used"
    created = datetime.fromisoformat(pick["created_at"])
    return "expired" if now - created > PICK_TTL else "pending"


def _stored(value) -> dict:
    try:
        if (not isinstance(value, dict) or value.get("schema_version") != 1
                or type(value.get("revision")) is not int or value["revision"] < 1 or not isinstance(value.get("picks"), list)):
            raise PickError()
        picks = []
        for row in value["picks"]:
            if not re.fullmatch(r"pick-[0-9a-f]{12}", str(row.get("id"))):
                raise PickError()
            validate_url(row.get("url"))
            datetime.fromisoformat(row["created_at"])
            if row.get("scope") not in ("page_meta", "editor_title") or not _text(row.get("title"), 300):
                raise PickError()
            picks.append(dict(row))
    except (PickError, KeyError, TypeError, ValueError, AttributeError):
        raise StateError("Stored editor picks are invalid") from None
    return {"revision": value["revision"], "picks": picks}


def read_picks(store) -> dict:
    try:
        value = store.load(PICKS_PATH)
    except StateError:
        raise
    except Exception:
        raise StateError("Editor picks could not be read") from None
    return _empty() if value is None else _stored(value)


def _save(store, current: dict, picks: list[dict], now: datetime) -> dict:
    value = {"schema_version": 1, "revision": current["revision"] + 1,
             "updated_at": now.astimezone(timezone.utc).isoformat(), "picks": picks}
    try:
        store.save(PICKS_PATH, value)
    except StateConflict:
        raise StateConflict("Editor picks revision conflict") from None
    return _stored(value)


def new_pick(*, url: str, page: dict | None, title: str = "", note_zh: str = "", note_en: str = "", now: datetime) -> dict:
    """Build a pick from a verified page read, or a headline-only pick with the editor's title."""
    note_zh, note_en = _text(note_zh, 400), _text(note_en, 400)
    if page:
        return {"id": "pick-" + secrets.token_hex(6), "url": validate_url(page["url"]), "scope": "page_meta",
                "title": _clean(page["title"], 300), "description": _clean(page.get("description"), 1000),
                "site_name": _clean(page.get("site_name"), 120), "note_zh": note_zh, "note_en": note_en,
                "created_at": now.astimezone(timezone.utc).isoformat(), "used_on": None}
    title = _text(title, 300)
    if not title:
        raise PickError("title_required")
    url = validate_url(url)
    return {"id": "pick-" + secrets.token_hex(6), "url": url, "scope": "editor_title", "title": title,
            "description": "", "site_name": urlsplit(url).hostname.removeprefix("www."), "note_zh": note_zh,
            "note_en": note_en, "created_at": now.astimezone(timezone.utc).isoformat(), "used_on": None}


def write_change(store, change: dict, expected_revision, *, now: datetime | None = None, fetch=fetch_page) -> dict:
    """Apply one admin change (add or delete) with a revision check."""
    now = now or datetime.now(timezone.utc)
    if type(expected_revision) is not int or expected_revision < 0 or not isinstance(change, dict):
        raise PickError()
    current = read_picks(store)
    if current["revision"] != expected_revision:
        raise StateConflict("Editor picks revision conflict")
    picks = [dict(row) for row in current["picks"]]
    action = change.get("action")
    if action == "add":
        if set(change) - {"action", "url", "title", "note_zh", "note_en"}:
            raise PickError()
        url = validate_url(change.get("url"))
        if any(row["url"] == url and status_of(row, now) == "pending" for row in picks):
            raise PickError("duplicate_pick")
        try:
            page = fetch(url)
        except PickError as error:
            if error.code in ("invalid_url", "url_not_public"):
                raise
            page = None
        pick = new_pick(url=url, page=page, title=change.get("title") or "", note_zh=change.get("note_zh") or "",
                        note_en=change.get("note_en") or "", now=now)
        # Keep the most recent entries; old used/expired rows drop off first.
        picks = (picks + [pick])[-MAX_STORED:]
    elif action == "delete":
        identifier = change.get("id")
        if set(change) != {"action", "id"} or not isinstance(identifier, str):
            raise PickError()
        index = next((i for i, row in enumerate(picks) if row["id"] == identifier), None)
        if index is None:
            raise PickError("not_found")
        if picks[index].get("used_on"):
            raise PickError("already_used")
        del picks[index]
    else:
        raise PickError()
    return _save(store, current, picks, now)


def pending_for_edition(state: dict, *, now: datetime) -> list[dict]:
    pending = [row for row in state["picks"] if status_of(row, now) == "pending"]
    return sorted(pending, key=lambda row: row["created_at"])[:MAX_PER_EDITION]


def mark_used(store, ids: list[str], *, day: str, now: datetime) -> None:
    """Record that these picks went out in the edition for ``day``; one retry on conflict."""
    for attempt in range(2):
        current = read_picks(store)
        picks = [dict(row) for row in current["picks"]]
        changed = False
        for row in picks:
            if row["id"] in ids and not row.get("used_on"):
                row["used_on"] = day
                changed = True
        if not changed:
            return
        try:
            _save(store, current, picks, now)
            return
        except StateConflict:
            if attempt:
                raise


def public_rows(state: dict, *, now: datetime) -> list[dict]:
    """Admin listing, newest first, with a computed status."""
    rows = [{**row, "status": status_of(row, now)} for row in state["picks"]]
    return sorted(rows, key=lambda row: row["created_at"], reverse=True)


def edition_items(picks: list[dict]) -> list[dict]:
    """Renderer-ready items for the digest (verbatim page text, labelled notes)."""
    return [{"id": row["id"], "url": row["url"], "title": row["title"], "description": row.get("description", ""),
             "site_name": row.get("site_name", ""), "scope": row["scope"],
             "note_en": row.get("note_en", ""), "note_zh": row.get("note_zh", "")} for row in picks]


def url_key(url: str) -> str:
    """Comparable form for deduplicating against collected articles (no query or fragment)."""
    try:
        parts = urlsplit(url.strip())
    except (AttributeError, ValueError):
        return ""
    host = (parts.hostname or "").lower().removeprefix("www.")
    return host + parts.path.rstrip("/")
