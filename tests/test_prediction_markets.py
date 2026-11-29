import unittest
from datetime import datetime, timezone

from levyquant import prediction_markets as pm
from levyquant.render import format_probability, render_bilingual_digest, render_digest

NOW = datetime(2026, 11, 28, 11, 45, tzinfo=timezone.utc)


def kalshi_market(suffix, bid, ask, last, status="active"):
    return {"ticker": f"KXFEDDECISION-26DEC-{suffix}", "status": status,
            "yes_bid_dollars": bid, "yes_ask_dollars": ask, "last_price_dollars": last}


def poly_market(label, bid, ask, last):
    return {"groupItemTitle": label, "bestBid": bid, "bestAsk": ask, "lastTradePrice": last, "closed": False}


class FakeFetch:
    def __init__(self, *, kalshi=True, polymarket=True):
        self.kalshi, self.polymarket, self.urls = kalshi, polymarket, []

    def __call__(self, url, timeout):
        self.urls.append(url)
        if url.startswith(pm.KALSHI_API):
            if not self.kalshi:
                raise OSError("offline")
            if "/events?" in url:
                return {"events": [
                    {"event_ticker": "KXFEDDECISION-26DEC", "strike_date": "2026-12-09T19:00:00Z"},
                    {"event_ticker": "KXFEDDECISION-26OCT", "strike_date": "2026-10-28T18:00:00Z"},
                    {"event_ticker": "../bad", "strike_date": "2026-12-20T19:00:00Z"},
                ]}
            return {"markets": [kalshi_market("H25", "0.9300", "0.9400", "0.9300"),
                                kalshi_market("H0", "0.0300", "0.0400", "0.0400"),
                                kalshi_market("C25", "0.0000", "0.5000", "0.0100"),
                                kalshi_market("C26", None, None, None),
                                kalshi_market("H26", "0.02", "0.03", "0.03", status="settled")]}
        if not self.polymarket:
            raise OSError("offline")
        return [{"title": "Fed Decision in December?", "slug": "fed-decision-in-december-2026",
                 "endDate": "2026-12-10T04:59:00Z",
                 "markets": [poly_market("25 bps increase", "0.94", "0.95", "0.95"),
                             poly_market("No change", "0.037", "0.04", "0.041"),
                             poly_market("Something else", "0.5", "0.5", "0.5")]},
                {"title": "Fed decisions (Oct-Jan)", "slug": "fed-decisions-oct-jan", "endDate": "2027-01-27T23:59:00Z",
                 "markets": [poly_market("No change", "0.4", "0.5", "0.4")]},
                {"title": "Fed Decision in December?", "slug": "Bad Slug!", "endDate": "2026-12-10T04:59:00Z",
                 "markets": [poly_market("No change", "0.1", "0.1", "0.1")]}]


def outcome(snapshot, key, venue):
    return next(row[venue] for row in snapshot["meetings"][0]["outcomes"] if row["key"] == key)


class QuoteTests(unittest.TestCase):
    def test_midpoint_last_trade_and_invalid_values(self):
        self.assertEqual(pm.quote_probability("0.93", "0.94", "0.5"), 0.935)
        self.assertEqual(pm.quote_probability("0.0", "0.5", "0.01"), 0.01)  # wide spread uses last trade
        self.assertIsNone(pm.quote_probability(None, None, None))
        self.assertIsNone(pm.quote_probability(True, "0.4", "1.5"))
        self.assertEqual(pm.quote_probability("0.6", "0.5", "0.55"), 0.55)  # crossed book uses last trade

    def test_probability_formatting(self):
        self.assertEqual(format_probability(0.935), "94%")
        self.assertEqual(format_probability(0.005), "<1%")
        self.assertEqual(format_probability(0.995), ">99%")
        self.assertEqual(format_probability(None), "—")
        self.assertEqual(format_probability(1.5), "—")
        self.assertEqual(format_probability(True), "—")


class CollectTests(unittest.TestCase):
    def test_reads_both_venues_for_upcoming_meeting_only(self):
        fetch = FakeFetch()
        snapshot = pm.collect_fed_odds(now=NOW, fetch=fetch)
        self.assertEqual([m["meeting_date"] for m in snapshot["meetings"]], ["2026-12-09"])
        meeting = snapshot["meetings"][0]
        self.assertEqual(meeting["kalshi_url"], pm.KALSHI_PAGE)
        self.assertEqual(meeting["polymarket_url"], "https://polymarket.com/event/fed-decision-in-december-2026")
        self.assertEqual(outcome(snapshot, "hike25", "kalshi"), 0.935)
        self.assertEqual(outcome(snapshot, "hike25", "polymarket"), 0.945)
        self.assertEqual(outcome(snapshot, "cut25", "kalshi"), 0.01)
        self.assertIsNone(outcome(snapshot, "cut_gt25", "kalshi"))
        self.assertIsNone(outcome(snapshot, "hike_gt25", "kalshi"))  # settled market ignored
        self.assertEqual([row["key"] for row in meeting["outcomes"]], list(pm.OUTCOMES))
        self.assertFalse(any("bad" in url.lower() for url in fetch.urls[1:] if "markets?" in url))

    def test_one_venue_failing_keeps_the_other(self):
        snapshot = pm.collect_fed_odds(now=NOW, fetch=FakeFetch(polymarket=False))
        self.assertEqual(snapshot["meetings"][0]["polymarket_url"], "")
        self.assertIsNone(outcome(snapshot, "hold", "polymarket"))
        snapshot = pm.collect_fed_odds(now=NOW, fetch=FakeFetch(kalshi=False))
        self.assertEqual(snapshot["meetings"][0]["meeting_date"], "2026-12-09")
        self.assertEqual(snapshot["meetings"][0]["kalshi_url"], "")
        self.assertEqual(outcome(snapshot, "hold", "polymarket"), 0.0385)

    def test_no_usable_venue_returns_none(self):
        self.assertIsNone(pm.collect_fed_odds(now=NOW, fetch=FakeFetch(kalshi=False, polymarket=False)))
        self.assertIsNone(pm.collect_fed_odds(now=NOW, fetch=lambda url, timeout: {"events": "bad"}))


class RenderTests(unittest.TestCase):
    def digest(self, language="en"):
        snapshot = pm.collect_fed_odds(now=NOW, fetch=FakeFetch())
        return {"title": "Lévy Quant Morning Briefing", "date": "2026-11-28", "cutoff": NOW.isoformat(),
                "language": language, "mode": "live", "coverage_warnings": [], "prediction_markets": snapshot,
                "sections": [{"id": "geopolitics_macro", "title": "GEOPOLITICS & MACRO", "items": [
                    {"title": "Item", "summary": "Summary", "analysis": "", "source_ids": ["a1"]}]}]}

    def test_block_renders_before_sections_with_links_and_note(self):
        html, text = render_digest(self.digest(), [])
        self.assertIn('data-digest-block="prediction-markets"', html)
        self.assertLess(html.index("FED RATE ODDS"), html.index("GEOPOLITICS &amp; MACRO"))
        self.assertIn('href="https://polymarket.com/event/fed-decision-in-december-2026"', html)
        self.assertIn("FOMC decision · Dec 9, 2026", text)
        self.assertIn("Hike 25 bp: Kalshi 94% · Polymarket 94%", text)
        self.assertIn("Cut 50 bp or more: Kalshi — · Polymarket —", text)
        self.assertIn("not a Lévy Quant forecast", text)
        self.assertIn("2026-11-28 06:45 EST", text)

    def test_bilingual_copy_has_matching_chinese_block(self):
        english, chinese = self.digest(), self.digest("zh-CN")
        html, text = render_bilingual_digest(english, chinese, [])
        self.assertEqual(html.count('data-digest-block="prediction-markets"'), 2)
        self.assertIn("美联储利率预期 · 预测市场", text)
        self.assertIn("议息决议 · 2026年12月9日", text)
        self.assertIn("加息 25 个基点: Kalshi 94% · Polymarket 94%", text)

    def test_missing_or_malformed_snapshot_renders_nothing(self):
        for snapshot in (None, "bad", {"meetings": [{"meeting_date": "soon", "outcomes": []}]}):
            digest = self.digest()
            digest["prediction_markets"] = snapshot
            html, _ = render_digest(digest, [])
            self.assertNotIn("prediction-markets", html)

    def test_unsafe_venue_url_is_not_linked(self):
        digest = self.digest()
        digest["prediction_markets"]["meetings"][0]["polymarket_url"] = "javascript:alert(1)"
        html, _ = render_digest(digest, [])
        self.assertNotIn("javascript:", html)
        self.assertIn(">Polymarket</th>", html)


if __name__ == "__main__":
    unittest.main()
