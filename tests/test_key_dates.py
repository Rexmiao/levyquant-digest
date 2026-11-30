"""Offline tests for key dates: official parsers, manual store, outputs, Space API, rendering."""
from copy import deepcopy
from datetime import date, datetime, timezone
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock

from levyquant import key_dates as kd
from levyquant import space_app
from levyquant.render import render_bilingual_digest, render_digest
from levyquant.state_store import StateConflict, StateError

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = kd.read_settings(ROOT / "config/key-dates.json")
NOW = datetime(2026, 11, 30, 20, 0, tzinfo=timezone.utc)
TODAY = date(2026, 11, 30)

FOMC_HTML = """
<h4>2026 FOMC Meetings</h4>
<div class="row fomc-meeting"><div class="fomc-meeting__month col"><strong>January</strong></div>
<div class="fomc-meeting__date col">27-28</div></div>
<div class="row fomc-meeting"><div class="fomc-meeting__month col"><strong>April/May</strong></div>
<div class="fomc-meeting__date col">30-1</div></div>
<div class="row fomc-meeting"><div class="fomc-meeting__month col"><strong>December</strong></div>
<div class="fomc-meeting__date col">8-9*</div></div>
<div class="row fomc-meeting"><div class="fomc-meeting__month col"><strong>October</strong></div>
<div class="fomc-meeting__date col">5 (notation vote)</div></div>
<h4>2027 FOMC Meetings</h4>
<div class="row fomc-meeting"><div class="fomc-meeting__month col"><strong>January</strong></div>
<div class="fomc-meeting__date col">26-27</div></div>
"""
BEA = {"Gross Domestic Product": {"release_dates": ["2026-12-23T13:30:00+00:00", "bad"]},
       "Personal Income and Outlays": {"release_dates": ["2026-12-23T13:30:00+00:00"]}}
SEC_RECORD = {"category": "Large accelerated filer", "fiscalYearEnd": "0125",
              "filings": {"recent": {"form": ["10-Q", "8-K", "10-Q", "10-K"],
                                     "reportDate": ["2026-07-26", "", "2026-04-26", "2026-01-25"]}}}


class MemoryStore:
    def __init__(self):
        self.values = {}
        self.ensure_state_branch = Mock()

    def load(self, path):
        return deepcopy(self.values.get(path))

    def save(self, path, value):
        self.values[path] = deepcopy(value)


def fake_fetch(*, fail=()):
    def fetch(url, timeout):
        if any(part in url for part in fail):
            raise OSError("offline")
        if url == kd.FOMC_URL:
            return FOMC_HTML.encode()
        if url == kd.BEA_URL:
            return json.dumps(BEA).encode()
        if "data.sec.gov" in url:
            return json.dumps(SEC_RECORD).encode()
        raise AssertionError(url)
    return fetch


def manual_event(**changes):
    event = {"date": "2026-12-11", "time": None, "category": "funding", "importance": 2,
             "title_zh": "政府拨款到期", "title_en": "Federal funding deadline", "tickers": [],
             "status": "confirmed", "source_url": "https://www.congress.gov/", "source_name": "Congress.gov",
             "note_zh": "停摆会推迟数据发布。", "note_en": ""}
    event.update(changes)
    return event


class OfficialSourceTests(unittest.TestCase):
    def test_fomc_page_parser_uses_the_decision_day_and_marks_projections(self):
        events = {row["date"]: row for row in kd.fomc_events(FOMC_HTML)}
        self.assertEqual(sorted(events), ["2026-01-28", "2026-05-01", "2026-12-09", "2027-01-27"])
        self.assertIn("dot plot", events["2026-12-09"]["title_en"])
        self.assertNotIn("dot plot", events["2026-01-28"]["title_en"])
        self.assertEqual(events["2026-12-09"]["time"], "14:00")
        self.assertEqual(events["2026-12-09"]["importance"], 1)
        self.assertEqual(events["2026-12-09"]["source_url"], kd.FOMC_URL)

    def test_bea_and_bls_dates_keep_new_york_times_and_periods(self):
        bea = kd.bea_events(BEA)
        self.assertEqual([(row["category"], row["date"], row["time"]) for row in bea],
                         [("gdp", "2026-12-23", "08:30"), ("pce", "2026-12-23", "08:30")])
        bls = {row["id"]: row for row in kd.bls_events(SETTINGS)}
        self.assertEqual(bls["nfp-2026-12-04"]["period"], "2026-11")
        self.assertEqual(bls["cpi-2026-12-10"]["time"], "08:30")
        self.assertIn("November 2026", bls["cpi-2026-12-10"]["title_en"])
        self.assertIn("2026年11月", bls["cpi-2026-12-10"]["title_zh"])

    def test_sec_deadline_is_tentative_and_follows_filer_category(self):
        events = kd.sec_deadline_events(SEC_RECORD, "NVDA", today=TODAY)
        self.assertEqual(len(events), 1)
        self.assertEqual((events[0]["date"], events[0]["status"], events[0]["category"]),
                         ("2026-12-04", "tentative", "sec_filing"))
        self.assertIn("10-Q", events[0]["title_en"])
        annual = {**SEC_RECORD, "fiscalYearEnd": "1025"}
        self.assertIn("10-K", kd.sec_deadline_events(annual, "NVDA", today=TODAY)[0]["title_en"])
        smaller = {**SEC_RECORD, "category": "Non-accelerated filer"}
        self.assertEqual(kd.sec_deadline_events(smaller, "NVDA", today=TODAY)[0]["date"], "2026-12-09")
        self.assertEqual(kd.sec_deadline_events({"filings": {}}, "NVDA", today=TODAY), [])

    def test_one_failing_source_is_named_and_the_others_remain(self):
        events, gaps = kd.collect_official(SETTINGS, now=NOW, fetch=fake_fetch(fail=(kd.BEA_URL,)),
                                           sec_tickers=[{"ticker": "NVDA", "cik": 1045810}])
        self.assertEqual(gaps, ["BEA release schedule"])
        categories = {row["category"] for row in events}
        self.assertTrue({"fomc", "cpi", "nfp", "sec_filing"} <= categories)
        self.assertNotIn("gdp", categories)


class ManualStoreTests(unittest.TestCase):
    def test_add_update_annotate_month_note_and_delete_with_revisions(self):
        store = MemoryStore()
        self.assertEqual(kd.read_manual(store)["revision"], 0)
        state = kd.write_manual(store, {"action": "add", "event": manual_event()}, 0, now=NOW)
        self.assertEqual(state["revision"], 1)
        event = state["events"][0]
        self.assertRegex(event["id"], r"^manual-[0-9a-f]{12}$")
        self.assertEqual((event["origin"], event["importance"]), ("manual", 2))
        state = kd.write_manual(store, {"action": "update", "id": event["id"],
                                        "event": manual_event(importance=1, date="2026-12-12")}, 1, now=NOW)
        self.assertEqual((state["events"][0]["date"], state["events"][0]["importance"]), ("2026-12-12", 1))
        state = kd.write_manual(store, {"action": "annotate", "id": "fomc-2026-12-09",
                                        "annotation": {"importance": 1, "note_zh": "看点阵图。", "note_en": ""}}, 2, now=NOW)
        state = kd.write_manual(store, {"action": "month_note", "month": "2026-12",
                                        "note": {"zh": "12 月 3–10 日最密集。", "en": ""}}, 3, now=NOW)
        self.assertEqual(state["month_notes"]["2026-12"]["zh"], "12 月 3–10 日最密集。")
        with self.assertRaises(StateConflict):
            kd.write_manual(store, {"action": "delete", "id": event["id"]}, 1, now=NOW)
        state = kd.write_manual(store, {"action": "delete", "id": event["id"]}, 4, now=NOW)
        self.assertEqual(state["events"], [])
        self.assertIn("fomc-2026-12-09", kd.read_manual(store)["annotations"])

    def test_invalid_events_are_rejected_before_any_save(self):
        store = MemoryStore()
        for event, code in ((manual_event(source_url="http://example.com/"), "source_url_required"),
                            (manual_event(source_url=""), "source_url_required"),
                            (manual_event(title_zh="", title_en=""), "invalid_key_date"),
                            (manual_event(date="2026-13-01"), "invalid_key_date"),
                            (manual_event(category="crypto"), "invalid_key_date"),
                            (manual_event(importance=4), "invalid_key_date"),
                            (manual_event(tickers=["nvda"]), "invalid_key_date"),
                            ({**manual_event(), "id": "manual-000000000000"}, "invalid_key_date")):
            with self.subTest(event=event), self.assertRaises(kd.KeyDatesError) as caught:
                kd.write_manual(store, {"action": "add", "event": event}, 0, now=NOW)
            self.assertEqual(caught.exception.code, code)
        with self.assertRaises(kd.KeyDatesError):
            kd.write_manual(store, {"action": "annotate", "id": "manual-abcdefabcdef", "annotation": {}}, 0, now=NOW)
        self.assertEqual(store.values, {})

    def test_corrupt_stored_state_is_a_state_error(self):
        store = MemoryStore()
        store.values[kd.MANUAL_PATH] = {"schema_version": 1, "revision": 1, "events": [{"id": "x"}]}
        with self.assertRaises(StateError):
            kd.read_manual(store)


class OutputTests(unittest.TestCase):
    def merged(self):
        store = MemoryStore()
        kd.write_manual(store, {"action": "add", "event": manual_event()}, 0, now=NOW)
        kd.write_manual(store, {"action": "annotate", "id": "nfp-2026-12-04",
                                "annotation": {"importance": 1, "note_zh": "预期门槛低。", "note_en": "A low bar."}}, 1, now=NOW)
        manual = kd.read_manual(store)
        official, _ = kd.collect_official(SETTINGS, now=NOW, fetch=fake_fetch(),
                                          sec_tickers=[{"ticker": "NVDA", "cik": 1045810}])
        return kd.merge(official, manual, today=TODAY), manual

    def test_merge_applies_annotations_and_public_schema_is_stable(self):
        events, manual = self.merged()
        nfp = next(row for row in events if row["id"] == "nfp-2026-12-04")
        self.assertEqual((nfp["note_zh"], nfp["note_en"]), ("预期门槛低。", "A low bar."))
        self.assertTrue(all(TODAY.isoformat() > row["date"] or row["date"] <= "2027-12-31" for row in events))
        self.assertEqual(events, sorted(events, key=lambda row: (row["date"], row["time"] or "99:99",
                                                                  row["importance"], row["id"])))
        document = kd.public_document(events, SETTINGS, manual, now=NOW, gaps=["x"])
        self.assertEqual(document["schema"], "levyquant-calendar/1")
        self.assertEqual(document["timezone"], "America/New_York")
        self.assertEqual(set(document["events"][0]), set(kd.PUBLIC_FIELDS))
        self.assertEqual(document["editorial"]["label"], "editorial")
        self.assertEqual(document["month_notes"]["label"], "editorial")
        manual_rows = [row for row in document["events"] if row["origin"] == "manual"]
        self.assertEqual(len(manual_rows), 1)
        self.assertEqual(document["gaps"], ["x"])
        json.dumps(document)

    def test_full_view_day_is_the_first_trading_day(self):
        self.assertTrue(kd.is_full_view_day(date(2026, 12, 1)))
        self.assertFalse(kd.is_full_view_day(date(2026, 12, 2)))
        self.assertTrue(kd.is_full_view_day(date(2027, 1, 4)))   # Jan 1 is a Friday holiday
        self.assertTrue(kd.is_full_view_day(date(2025, 9, 2)))   # Labor Day 2025 is Mon Sep 1
        self.assertFalse(kd.is_full_view_day(date(2025, 9, 1)))
        self.assertTrue(kd.is_full_view_day(date(2026, 8, 3)))   # Aug 1 is a Saturday

    def test_kalshi_ladder_quotes_two_rungs_and_rejects_another_release(self):
        event = {"id": "nfp-2026-12-04", "category": "nfp", "date": "2026-12-04", "period": "2026-11"}
        def market(strike, bid, ask, settles="2026-12-04T15:00:00Z"):
            return {"status": "active", "strike_type": "greater", "floor_strike": strike,
                    "yes_sub_title": f"Above {strike:,}", "yes_bid_dollars": bid, "yes_ask_dollars": ask,
                    "last_price_dollars": bid, "expected_expiration_time": settles}
        markets = [market(50000, "0.76", "0.77"), market(90000, "0.51", "0.52"), market(100000, "0.44", "0.45")]
        urls = []
        quote = kd.kalshi_ladder(event, fetch=lambda url, t: urls.append(url) or {"markets": markets})
        self.assertTrue(urls[0].endswith("event_ticker=KXPAYROLLS-26NOV"))
        self.assertEqual([(rung["label"], rung["probability"]) for rung in quote["rungs"]],
                         [("Above 90,000", 0.515), ("Above 100,000", 0.445)])
        moved = [market(90000, "0.51", "0.52", settles="2027-01-08T15:00:00Z")]
        self.assertIsNone(kd.kalshi_ladder(event, fetch=lambda url, t: {"markets": moved}))
        self.assertIsNone(kd.kalshi_ladder({**event, "category": "fomc"}))
        self.assertIsNone(kd.kalshi_ladder(event, fetch=Mock(side_effect=OSError)))

    def test_briefing_block_and_rendering_in_both_languages(self):
        events, manual = self.merged()
        manual["month_notes"] = {"2026-12": {"en": "Dense risk window.", "zh": "风险最密集的窗口。"}}
        quote = {"venue": "Kalshi", "url": "https://kalshi.com/markets/kxpayrolls", "label_en": "Payrolls",
                 "label_zh": "非农新增", "rungs": [{"label": "Above 90,000", "probability": 0.515}]}
        block = kd.briefing_block(events, SETTINGS, manual, today=date(2026, 12, 1), full=True,
                                  quotes={"nfp-2026-12-04": quote})
        self.assertEqual(block["mode"], "full")
        self.assertTrue(all("2026-12-01" <= row["date"] <= "2026-12-31" for row in block["events"]))
        digest = {"title": "Lévy Quant Morning Briefing", "date": "2026-12-01", "cutoff": NOW.isoformat(),
                  "language": "en", "mode": "live", "coverage_warnings": [], "key_dates": block, "sections": []}
        html, text = render_bilingual_digest(digest, {**digest, "language": "zh-CN"}, [])
        self.assertEqual(html.count('data-digest-block="key-dates"'), 2)
        for expected in ("KEY DATES · NEXT 30 DAYS", "1. Can move the whole market", "Editor's view: Dense risk window.",
                         "Fri, Dec 4 · 08:30 ET — Employment Situation", "This month (editorial): A low bar.",
                         "Kalshi · Payrolls: Above 90,000 52%", "Why it matters (editorial):",
                         "关键日期 · 未来 30 天", "编辑总评: 风险最密集的窗口。", "本月看点（编辑观点）: 预期门槛低。",
                         "12月4日（周五） 08:30", "NVDA 10-Q statutory filing deadline (estimated) (tentative)",
                         "NVDA 季报（10-Q）法定提交截止日（估算）（待定）", "Kalshi · 非农新增: 高于 90,000 52%",
                         "3. Usually ignorable", "not investment advice"):
            self.assertIn(expected, text)
        self.assertNotIn("停摆会推迟数据发布。", text.split("简体中文版")[0])  # Chinese-only note stays in Chinese
        english_html = html.split('data-digest-language="zh-CN"')[0]
        for expected in ("Dec 2026", ">Jobs<", ">NVDA 10-Q<", ">FOMC<", ">CPI<", ">Funding<", "can move the whole market"):
            self.assertIn(expected, english_html)  # month grid, email-safe table
        self.assertIn("border:2px solid #1a3d7c;", english_html)  # today outlined
        for expected in ("2026年12月", ">非农<", ">议息<", ">拨款到期<", "粗框：今天"):
            self.assertIn(expected, html)
        self.assertLess(english_html.index("Dec 2026"), english_html.index("1. Can move the whole market"))
        self.assertNotIn("<script", html)
        line = kd.briefing_block(events, SETTINGS, manual, today=date(2026, 12, 2), full=False)
        self.assertEqual(line["mode"], "next")
        html, text = render_digest({**digest, "key_dates": line}, [])
        self.assertIn('data-digest-block="key-dates-next"', html)
        self.assertIn("Next key date: Fri, Dec 4 · 08:30 ET · Employment Situation", text)
        self.assertIn("(in 2 days)", text)
        self.assertLess(html.index("key-dates-next"), html.index("Information cutoff") + 10 ** 6)
        self.assertIsNone(kd.briefing_block([], SETTINGS, manual, today=TODAY, full=True))


ENV = {"GITHUB_TOKEN": "offline-github-key", "STATE_ENCRYPTION_KEY": "A" * 43,
       "SPACE_ADMIN_TOKEN": "test_admin_token_" + "x" * 32, "DIGEST_PUBLIC_BASE_URL": "https://example.hf.space"}
AUTH = "Bearer " + ENV["SPACE_ADMIN_TOKEN"]


class SpaceKeyDatesTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore()
        self.app = space_app.SpaceApplication(ENV, store_factory=lambda: self.store)
        self.app._key_dates_fetch = fake_fetch()

    def call(self, method, path, body=None, auth=AUTH):
        return self.app.handle_api(method, path, body, authorization=auth, client_id="client")

    def test_public_calendar_and_admin_round_trip(self):
        status, document = self.call("GET", "/api/calendar.json", auth=None)
        self.assertEqual((status, document["schema"]), (200, "levyquant-calendar/1"))
        self.assertTrue(any(row["id"] == "fomc-2026-12-09" for row in document["events"]))
        status, admin = self.call("GET", "/api/admin/key-dates")
        self.assertEqual(admin["revision"], 0)
        status, saved = self.call("POST", "/api/admin/key-dates", {"revision": 0, "change": {
            "action": "add", "event": manual_event(date=datetime.now(timezone.utc).date().isoformat())}})
        self.assertEqual((status, saved["revision"]), (200, 1))
        self.assertTrue(any(row["origin"] == "manual" for row in saved["events"]))
        _, document = self.call("GET", "/api/calendar.json", auth=None)
        self.assertTrue(any(row["origin"] == "manual" for row in document["events"]))  # cache refreshed on write
        for body, code in (({"revision": 0, "change": {"action": "add", "event": manual_event()}}, 409),
                           ({"revision": 1, "change": {"action": "add", "event": manual_event(source_url="")}}, 400),
                           ({"revision": 1, "change": {"action": "nope"}}, 400),
                           ({"revision": 1, "change": {}, "extra": 1}, 400)):
            with self.subTest(body=body), self.assertRaises(space_app.AppError) as caught:
                self.call("POST", "/api/admin/key-dates", body)
            self.assertEqual(caught.exception.status, code)
        with self.assertRaises(space_app.AppError) as caught:
            self.call("GET", "/api/admin/key-dates", auth=None)
        self.assertEqual(caught.exception.status, 401)

    def test_public_calendar_survives_unavailable_state(self):
        app = space_app.SpaceApplication(ENV, store_factory=Mock(side_effect=StateError("offline")))
        app._key_dates_fetch = fake_fetch()
        status, document = app.handle_api("GET", "/api/calendar.json", None, client_id="c")
        self.assertEqual(status, 200)
        self.assertIn("manual events", document["gaps"])
        with self.assertRaises(space_app.AppError) as caught:
            app.handle_api("GET", "/api/admin/key-dates", None, authorization=AUTH, client_id="c")
        self.assertEqual(caught.exception.status, 503)

    def test_http_response_is_public_and_cross_origin_readable(self):
        server = space_app.SpaceHTTPServer(("127.0.0.1", 0), self.app)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        connection = http.client.HTTPConnection(*server.server_address, timeout=5)
        try:
            connection.request("GET", "/api/calendar.json")
            response = connection.getresponse()
            headers, body = dict(response.getheaders()), json.loads(response.read())
        finally:
            connection.close()
        self.assertEqual(response.status, 200)
        self.assertEqual(headers["Access-Control-Allow-Origin"], "*")
        self.assertEqual(headers["Cache-Control"], "public, max-age=300")
        self.assertEqual(body["schema"], "levyquant-calendar/1")
        connection = http.client.HTTPConnection(*server.server_address, timeout=5)
        try:
            connection.request("GET", "/api/public/preview")
            other = dict(connection.getresponse().getheaders())
        finally:
            connection.close()
        self.assertNotIn("Access-Control-Allow-Origin", other)

    def test_calendar_page_is_served_with_the_shared_theme_script(self):
        page = (ROOT / "runtime/huggingface/static/calendar.html").read_text(encoding="utf-8")
        self.assertIn('data-page="calendar"', page)
        self.assertIn('href="/api/calendar.json"', page)
        for name in ("index.html", "archive.html"):
            self.assertIn('href="/calendar"', (ROOT / "runtime/huggingface/static" / name).read_text(encoding="utf-8"))
        app = space_app.SpaceApplication(ENV, static_root=ROOT / "runtime/huggingface/static",
                                         store_factory=lambda: self.store)
        server = space_app.SpaceHTTPServer(("127.0.0.1", 0), app)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        connection = http.client.HTTPConnection(*server.server_address, timeout=5)
        try:
            connection.request("GET", "/calendar")
            response = connection.getresponse()
            body = response.read().decode()
        finally:
            connection.close()
        self.assertEqual(response.status, 200)
        self.assertIn("Market calendar", body)
        self.assertIn(space_app.THEME_BOOTSTRAP_CSP, response.getheader("Content-Security-Policy"))


if __name__ == "__main__":
    unittest.main()
