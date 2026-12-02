import json
from datetime import date, datetime, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from levyquant import coverage_research as column
from levyquant.render import render_bilingual_digest, render_digest

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 11, 28)
NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


def settings():
    return column.read_settings(ROOT / "config/coverage-research.json")


def sec_record(rows):
    keys = ("form", "filingDate", "items", "accessionNumber", "primaryDocument")
    return {"filings": {"recent": {key: [row[index] for row in rows] for index, key in enumerate(keys)}}}


def approved(**changes):
    item = {"ticker": "MU", "kind": "earnings", "title_zh": "美光 FQ1 财报", "title_en": "Micron FQ1 results",
            "summary_zh": "摘要。", "summary_en": "Summary.", "status": "approved",
            "sources": [{"name": "Micron 10-Q", "url": "https://www.sec.gov/example", "period": "FQ1 2027",
                         "retrieved": "2026-11-27"}]}
    item.update(changes)
    return item


class SettingsTests(unittest.TestCase):
    def test_shipped_settings_cover_the_confirmed_names(self):
        value = settings()
        self.assertEqual([row["ticker"] for row in value["tickers"]],
                         ["NBIS", "AVGO", "AMD", "GOOGL", "NVDA", "SNDK", "MU", "ANTHROPIC"])
        self.assertIsNone(next(row for row in value["tickers"] if row["ticker"] == "ANTHROPIC")["cik"])

    def test_cloud_config_enables_preview_but_sends_need_the_switch(self):
        config = json.loads((ROOT / "config/cloud.json").read_text(encoding="utf-8"))
        self.assertIs(config["coverage_research"], True)
        self.assertTrue(column.column_enabled(config, "preview", {}))
        self.assertTrue(column.column_enabled(config, "preview-email", {}))
        self.assertFalse(column.column_enabled(config, "send", {}))
        self.assertFalse(column.column_enabled(config, "send", {"COVERAGE_RESEARCH_SEND": "yes"}))
        self.assertTrue(column.column_enabled(config, "send", {"COVERAGE_RESEARCH_SEND": "TRUE"}))
        self.assertFalse(column.column_enabled({**config, "coverage_research": False}, "preview", {}))


class CalendarTests(unittest.TestCase):
    def test_text_dates_need_month_day_and_year(self):
        self.assertEqual(column.parse_text_date("on Wednesday, December 9, 2026"), ["2026-12-09"])
        self.assertEqual(column.parse_text_date("Jan. 5, 2027 and Sept 30, 2027"), ["2027-01-05", "2027-09-30"])
        self.assertEqual(column.parse_text_date("on December 9"), [])
        self.assertEqual(column.parse_text_date("February 30, 2027"), [])

    def test_filings_keep_results_forms_inside_the_window(self):
        record = sec_record([
            ("8-K", "2026-11-17", "2.02,9.01", "0001045810-26-000088", "nvda-20261117.htm"),
            ("8-K", "2026-11-23", "5.02,9.01", "0001045810-26-000090", "nvda-20261122.htm"),
            ("10-Q", "2026-11-20", "", "0001045810-26-000089", "nvda-10q.htm"),
            ("4", "2026-11-23", "", "0001696841-26-000016", "form4.xml"),
            ("10-K", "2026-10-01", "", "0001045810-26-000070", "old.htm"),
        ])
        events = column.filing_events(record, "NVDA", 1045810, today=TODAY, lookback_days=14)
        self.assertEqual([(e["date"], e["label_en"]) for e in events],
                         [("2026-11-17", "Results announced (8-K Item 2.02)"), ("2026-11-20", "Quarterly report filed (10-Q)")])
        self.assertEqual(events[0]["url"],
                         "https://www.sec.gov/Archives/edgar/data/1045810/000104581026000088/nvda-20261117.htm")

    def test_announcements_need_a_future_date_written_by_the_company(self):
        articles = [
            {"source_id": "ir_broadcom", "source": "Broadcom IR", "url": "https://investors.broadcom.com/a",
             "title": "Broadcom Inc. to Announce Fourth Quarter and Fiscal Year 2026 Financial Results on Wednesday, December 9, 2026"},
            {"source_id": "ir_sandisk", "source": "Sandisk IR", "url": "https://investor.sandisk.com/b",
             "title": "Sandisk to Report First Quarter Fiscal Year 2027 Results on October 29, 2026"},
            {"source_id": "ir_amd", "source": "AMD IR", "url": "https://ir.amd.com/c",
             "title": "AMD to Report Fiscal Third Quarter 2026 Financial Results"},
            {"source_id": "ir_nvidia", "source": "NVIDIA", "url": "https://nvidianews.nvidia.com/d",
             "title": "NVIDIA Announces Upcoming Event for Financial Community",
             "summary": "NVIDIA will present at a conference on January 12, 2027."},
            {"source_id": "ir_nvidia", "source": "NVIDIA", "url": "https://nvidianews.nvidia.com/e",
             "title": "Holiday gaming on December 20, 2026"},
            {"source_id": "unknown", "source": "Other", "url": "https://example.com/f",
             "title": "X to Report Results on December 1, 2026"},
        ]
        ids = {"ir_broadcom": "AVGO", "ir_sandisk": "SNDK", "ir_amd": "AMD", "ir_nvidia": "NVDA"}
        events = column.announcement_events(articles, ids, today=TODAY)
        self.assertEqual([(e["ticker"], e["date"]) for e in events], [("AVGO", "2026-12-09"), ("NVDA", "2027-01-12")])


class IndustryTests(unittest.TestCase):
    def test_keywords_match_names_sector_terms_and_chinese(self):
        def article(title, url, hour):
            return {"title": title, "url": url, "source": "Feed", "published_at": f"2026-11-28T{hour:02d}:00:00+00:00"}
        rows = [article("Micron raises HBM output", "https://a.example/1", 9),
                article("Data center power demand climbs", "https://a.example/2", 10),
                article("英伟达发布新品", "https://a.example/3", 8),
                article("Gameday recap: Mustangs win", "https://a.example/4", 11),
                article("Shamd mumu", "https://a.example/5", 11),  # no word-boundary match for AMD/MU
                article("Sponsored: AI infrastructure decisions", "https://a.example/6", 12),
                article("Micron raises HBM output", "https://a.example/1", 9),
                article("Micron raises HBM output", "https://a.example/1?mod=rss_business", 9)]
        items = column.industry_items(rows, settings())
        self.assertEqual([item["url"] for item in items], ["https://a.example/2", "https://a.example/1", "https://a.example/3"])
        self.assertEqual(items[1]["tickers"], ["MU"])
        self.assertEqual(items[2]["tickers"], ["NVDA"])


ALPHA = {"id": "alpha_lab", "name": "Alpha Lab", "optional": False, "url": "https://raw.example/alpha.json",
         "catalog_url": "https://github.com/Rexmiao/alpha-trading-lab/blob/main/docs/research/README.md"}
EQUITY = {"id": "equity_research", "name": "Equity Research", "optional": True, "url": "https://raw.example/equity.json",
          "catalog_url": "https://github.com/Rexmiao/equity-research/blob/main/docs/research/README.md"}


def entry(**changes):
    value = {"id": "weekend-closed-market", "date": "2026-11-28", "title_zh": "周末读数", "title_en": "Weekend readings",
             "summary_zh": "摘要。", "summary_en": "Summary 13/18.", "status": "published",
             "url": "https://github.com/Rexmiao/alpha-trading-lab/blob/main/docs/research/WEEKEND.md",
             "page": "https://alphalab.levyquant.ai/"}
    value.update(changes)
    return value


def index(*entries):
    return {"schema": "alpha-lab-research-index/1", "entries": list(entries)}


class ResearchIndexTests(unittest.TestCase):
    def load(self, documents, **kwargs):
        def fetch(url, timeout):
            value = documents.get(url)
            if isinstance(value, Exception):
                raise value
            return value
        with patch.object(column, "_fetch_index", side_effect=fetch):
            return column.load_indexes(kwargs.get("indexes", [ALPHA, EQUITY]), today=TODAY, lookback_days=7,
                                       limit=6, timeout=5)

    def test_recent_published_and_candidate_entries_merge_by_id(self):
        result = self.load({
            ALPHA["url"]: index(entry(), entry(id="tomorrow", date="2026-11-29", status="candidate"),
                                entry(id="old", date="2026-11-21"), entry(id="draft", status="draft"),
                                entry(id="bad-link", url="https://example.com/doc.md"), {"id": "Broken", "status": "published"}),
            EQUITY["url"]: {"schema": "equity-research-index/1", "entries": [
                entry(summary_en="Newer copy", date="2026-11-28"),
                entry(id="mu-fq1", date="2026-11-27", url="https://github.com/Rexmiao/equity-research/blob/main/MU.md")]},
        })
        self.assertEqual([(e["id"], e["status"], e["project"]) for e in result["items"]],
                         [("tomorrow", "candidate", "Alpha Lab"), ("weekend-closed-market", "published", "Alpha Lab"),
                          ("mu-fq1", "published", "Equity Research")])
        self.assertEqual(result["rejected"], 2)
        self.assertEqual(result["gaps"], [])
        self.assertEqual([c["name"] for c in result["catalogs"]], ["Alpha Lab", "Equity Research"])

    def test_missing_optional_index_is_silent_but_required_index_is_a_gap(self):
        result = self.load({ALPHA["url"]: OSError("offline"), EQUITY["url"]: OSError("404")})
        self.assertEqual((result["items"], result["gaps"], result["catalogs"]), ([], ["Alpha Lab"], []))
        result = self.load({ALPHA["url"]: {"schema": "other/2", "entries": []}, EQUITY["url"]: OSError("404")})
        self.assertEqual(result["gaps"], ["Alpha Lab"])

    def test_reader_link_prefers_levyquant_site_url_and_falls_back_to_github(self):
        site = "https://research.levyquant.ai/?note=er-mu-fy2026-q4"
        github = "https://github.com/Rexmiao/equity-research/blob/main/coverage/MU/2026-Q4_earnings.md"
        self.assertEqual(column.validate_index_entry(entry(url=github, site_url=site))["link"], site)
        for bad in ("https://research.example.com/x", "http://research.levyquant.ai/x", "https://levyquant.ai.evil.io/x", None):
            with self.subTest(bad=bad):
                self.assertEqual(column.validate_index_entry(entry(url=github, site_url=bad))["link"], github)
        with self.assertRaises(column.CoverageResearchError):  # the GitHub source stays required
            column.validate_index_entry(entry(url="https://research.levyquant.ai/x", site_url=site))
        snapshot = {"as_of": NOW.isoformat(), "preview": True, "tickers": [], "calendar": [], "industry": [], "gaps": [],
                    "research": {"items": [{**column.validate_index_entry(entry(url=github, site_url=site)),
                                            "project": "Equity Research"}],
                                 "catalogs": [{"name": "Equity Research", "url": "https://research.levyquant.ai/#equity"}]}}
        html, text = render_digest({"date": "2026-11-29", "cutoff": NOW.isoformat(), "language": "en", "mode": "live",
                                    "sections": [], "coverage_research": snapshot}, [])
        self.assertIn(f"Read the full note: {site}", text)
        self.assertNotIn(github, html + text)
        self.assertIn("Equity Research — https://research.levyquant.ai/#equity", text)

    def test_english_copy_uses_the_english_page_when_given(self):
        github = "https://github.com/Rexmiao/equity-research/blob/main/coverage/MU/2026-Q4_earnings.md"
        zh, en = ("https://research.levyquant.ai/?note=er-mu&lang=zh", "https://research.levyquant.ai/?note=er-mu&lang=en")
        item = {**column.validate_index_entry(entry(url=github, site_url=zh, site_url_en=en)), "project": "Equity Research"}
        self.assertEqual((item["link"], item["link_en"]), (zh, en))
        self.assertEqual(column.validate_index_entry(entry(url=github, site_url=zh, site_url_en="https://evil.example/"))["link_en"], zh)
        snapshot = {"as_of": NOW.isoformat(), "preview": False, "tickers": [], "calendar": [], "industry": [], "gaps": [],
                    "research": {"items": [item], "catalogs": []}}
        base = {"date": "2026-11-29", "cutoff": NOW.isoformat(), "mode": "live", "sections": [], "coverage_research": snapshot}
        _, text = render_bilingual_digest({**base, "language": "en"}, {**base, "language": "zh-CN"}, [])
        english, chinese = text.split("简体中文版", 1)
        self.assertIn(en, english)
        self.assertNotIn(zh, english)
        self.assertIn(zh, chinese)
        self.assertNotIn(en, chinese)

    def test_shipped_settings_point_at_both_github_indexes(self):
        indexes = settings()["research_indexes"]
        self.assertEqual([(i["id"], i["optional"]) for i in indexes], [("alpha_lab", False), ("equity_research", True)])
        self.assertTrue(all(i["url"].startswith("https://raw.githubusercontent.com/Rexmiao/") for i in indexes))


class CollectAndRenderTests(unittest.TestCase):
    def test_source_failures_become_gaps_and_research_leads_the_column(self):
        def research(url, timeout):
            if "equity-research" in url:
                raise OSError("404")
            return index(entry(status="candidate"))

        def fetch(cik, timeout):
            if cik == 723125:
                raise OSError("offline")
            return sec_record([("8-K", "2026-11-20", "2.02", "0000000000-26-000001", "doc.htm")])

        def collect(sources, **kwargs):
            kwargs["diagnostics"].extend({"name": s["name"], "status": "failed" if s["id"] == "semianalysis" else "ok"}
                                         for s in sources)
            return [], []
        def feed(source, timeout):
            if source["id"] == "ir_broadcom":
                return [{"source_id": "ir_broadcom", "source": "Broadcom IR", "url": "https://investors.broadcom.com/x",
                         "title": "Broadcom Inc. to Announce Results on Wednesday, December 9, 2026",
                         "published_at": None}]
            if source["id"] == "ir_amd":
                raise OSError("offline")
            return []
        with patch.object(column, "_fetch_sec", side_effect=fetch), patch.object(column, "collect_sources", side_effect=collect), \
                patch.object(column, "fetch_feed", side_effect=feed), patch.object(column, "_fetch_index", side_effect=research):
            snapshot = column.collect(settings(), now=NOW, collected_articles=[
                {"title": "Nebius expands AI cloud", "url": "https://n.example/1", "source": "CNBC",
                 "published_at": "2026-11-28T10:00:00+00:00"}])
        self.assertIn("SEC EDGAR (MU)", snapshot["gaps"])
        self.assertIn("SemiAnalysis", snapshot["gaps"])
        self.assertIn("AMD Investor Relations", snapshot["gaps"])  # failed
        self.assertIn("Sandisk Investor Relations", snapshot["gaps"])  # empty
        self.assertNotIn("Broadcom Investor Relations", snapshot["gaps"])  # undated entries are fine
        self.assertNotIn("Equity Research", snapshot["gaps"])  # optional index not yet public
        self.assertEqual([(e["ticker"], e["date"], e["kind"]) for e in snapshot["calendar"][:1]],
                         [("AVGO", "2026-12-09", "upcoming")])
        self.assertEqual(len([e for e in snapshot["calendar"] if e["kind"] == "filed"]), 6)
        self.assertEqual(snapshot["industry"][0]["tickers"], ["NBIS"])
        self.assertEqual([e["id"] for e in snapshot["research"]["items"]], ["weekend-closed-market"])

        digest = {"title": "Lévy Quant Morning Briefing", "date": "2026-11-28", "cutoff": NOW.isoformat(),
                  "language": "en", "mode": "live", "sections": [], "coverage_research": snapshot}
        html, text = render_digest(digest, [])
        self.assertIn("RESEARCH · PREVIEW", html)
        self.assertIn("Private preview only", html)
        self.assertIn("Alpha Lab · Nov 28, 2026 · Candidate finding · Read on GitHub: "
                      "https://github.com/Rexmiao/alpha-trading-lab/blob/main/docs/research/WEEKEND.md", text)
        self.assertLess(text.index("New research"), text.index("Earnings and catalyst calendar"))
        self.assertLess(text.index("Earnings and catalyst calendar"), text.index("Industry headlines"))
        self.assertIn("Full research catalogs: Alpha Lab — https://github.com/Rexmiao/alpha-trading-lab", text)
        self.assertIn("Unavailable today:", text)
        self.assertEqual(html.count(column.HTML_START), 1)
        stripped_html, stripped_text = column.strip(html, text)
        self.assertNotIn("RESEARCH · PREVIEW", stripped_html + stripped_text)
        self.assertNotIn("Weekend readings", stripped_html + stripped_text)
        self.assertIn("Lévy Quant Morning Briefing", stripped_html)

        chinese = {**digest, "language": "zh-CN", "title": "Lévy Quant 晨间简报"}
        html, text = render_bilingual_digest(digest, chinese, [])
        self.assertIn("研究 · 预览", html)
        self.assertIn("周末读数", text)
        self.assertIn("候选结论 · 在 GitHub 阅读", text)
        self.assertEqual(html.count(column.HTML_START), 2)
        self.assertNotIn("研究 · 预览", column.strip(html, text)[0] + column.strip(html, text)[1])

    def test_send_rendering_has_no_preview_notice_or_text_markers(self):
        snapshot = {"as_of": NOW.isoformat(), "preview": False, "tickers": ["MU"], "calendar": [], "industry": [],
                    "research": {"items": [], "catalogs": []}, "gaps": []}
        html, text = render_digest({"date": "2026-11-28", "cutoff": NOW.isoformat(), "language": "en", "mode": "live",
                                    "sections": [], "coverage_research": snapshot}, [])
        self.assertIn(">RESEARCH</h2>", html)
        self.assertNotIn("RESEARCH · PREVIEW", html + text)
        self.assertNotIn("Private preview only", html + text)
        self.assertNotIn(column.TEXT_START, text)


if __name__ == "__main__":
    unittest.main()
