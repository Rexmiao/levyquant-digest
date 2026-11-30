"""Offline tests for editor's picks: link reader guard, store, rendering and the Space API."""
from datetime import datetime, timedelta, timezone
import socket
import unittest
from unittest.mock import Mock, patch

from levyquant import editor_picks as ep
from levyquant import space_app
from levyquant.render import render_bilingual_digest, render_digest
from levyquant.state_store import StateConflict, StateError

NOW = datetime(2026, 11, 30, 20, 0, tzinfo=timezone.utc)
PAGE = {"url": "https://www.cnbc.com/2026/11/28/story.html", "title": "U.S. denies Iran claims",
        "description": "U.S. Central Command denied claims by Iran's navy chief.", "site_name": "CNBC", "published_at": ""}


class MemoryStore:
    def __init__(self):
        self.values = {}
        self.ensure_state_branch = Mock()

    def load(self, path):
        import copy
        return copy.deepcopy(self.values.get(path))

    def save(self, path, value):
        import copy
        self.values[path] = copy.deepcopy(value)


def ok_fetch(url):
    return {**PAGE, "url": url}


def blocked_fetch(url):
    raise ep.PickError("page_blocked")


class ReaderTests(unittest.TestCase):
    def test_only_public_https_links_are_read(self):
        for bad in ("http://example.com/", "ftp://x.com/", "https://user:pw@x.com/", "https://x.com:8443/",
                    "https://x.com/a b", "", None, "https://" + "a" * 1000):
            with self.subTest(url=bad), self.assertRaises(ep.PickError):
                ep.validate_url(bad)
        self.assertEqual(ep.validate_url("https://WWW.CNBC.com/a?x=1#frag"), "https://www.cnbc.com/a?x=1")
        for address in ("127.0.0.1", "10.0.0.5", "169.254.169.254", "192.168.1.2", "::1", "fd00::1"):
            with self.subTest(address=address):
                info = [(socket.AF_INET6 if ":" in address else socket.AF_INET, 1, 6, "", (address, 443))]
                with patch("socket.getaddrinfo", return_value=info), self.assertRaises(ep.PickError) as caught:
                    ep._public_host("news.example")
                self.assertEqual(caught.exception.code, "url_not_public")
        with patch("socket.getaddrinfo", return_value=[(socket.AF_INET, 1, 6, "", ("93.184.216.34", 443))]):
            ep._public_host("news.example")
        with self.assertRaises(ep.PickError):
            ep._public_host("localhost")

    def test_meta_parser_prefers_open_graph_and_ignores_scripts(self):
        html = ("<html><head><title>Fallback</title><meta property='og:title' content='Real &amp; Title'>"
                "<meta name='description' content='Plain description'><meta property='og:description' content='OG description'>"
                "<meta property='og:site_name' content='CNBC'><script>alert('x')</script></head><body>Body</body></html>")
        meta = ep.parse_meta(html)
        self.assertEqual((meta["title"], meta["description"], meta["site_name"]), ("Real & Title", "OG description", "CNBC"))
        self.assertEqual(ep.parse_meta("<title> Only  title </title>")["title"], "Only title")


class StoreTests(unittest.TestCase):
    def test_add_read_delete_expire_and_mark_used(self):
        store = MemoryStore()
        state = ep.write_change(store, {"action": "add", "url": PAGE["url"], "note_zh": "值得看。"}, 0, now=NOW, fetch=ok_fetch)
        pick = state["picks"][0]
        self.assertEqual((state["revision"], pick["scope"], pick["title"], pick["note_zh"]), (1, "page_meta", PAGE["title"], "值得看。"))
        with self.assertRaises(ep.PickError) as caught:
            ep.write_change(store, {"action": "add", "url": PAGE["url"]}, 1, now=NOW, fetch=ok_fetch)
        self.assertEqual(caught.exception.code, "duplicate_pick")
        with self.assertRaises(ep.PickError) as caught:
            ep.write_change(store, {"action": "add", "url": "https://www.wsj.com/x"}, 1, now=NOW, fetch=blocked_fetch)
        self.assertEqual(caught.exception.code, "title_required")
        state = ep.write_change(store, {"action": "add", "url": "https://www.wsj.com/x", "title": "WSJ headline"}, 1,
                                now=NOW + timedelta(minutes=1), fetch=blocked_fetch)
        wsj = state["picks"][1]
        self.assertEqual((wsj["scope"], wsj["title"], wsj["description"], wsj["site_name"]),
                         ("editor_title", "WSJ headline", "", "wsj.com"))
        with self.assertRaises(StateConflict):
            ep.write_change(store, {"action": "delete", "id": wsj["id"]}, 1, now=NOW, fetch=ok_fetch)
        chosen = ep.pending_for_edition(ep.read_picks(store), now=NOW + timedelta(hours=1))
        self.assertEqual([row["id"] for row in chosen], [pick["id"], wsj["id"]])
        self.assertEqual(ep.pending_for_edition(ep.read_picks(store), now=NOW + timedelta(hours=49)), [])
        rows = ep.public_rows(ep.read_picks(store), now=NOW + timedelta(hours=49))
        self.assertEqual({row["status"] for row in rows}, {"expired"})
        ep.mark_used(store, [pick["id"]], day="2026-12-01", now=NOW)
        state = ep.read_picks(store)
        self.assertEqual(ep.status_of(state["picks"][0], NOW), "used")
        with self.assertRaises(ep.PickError) as caught:
            ep.write_change(store, {"action": "delete", "id": pick["id"]}, state["revision"], now=NOW, fetch=ok_fetch)
        self.assertEqual(caught.exception.code, "already_used")
        state = ep.write_change(store, {"action": "delete", "id": wsj["id"]}, state["revision"], now=NOW, fetch=ok_fetch)
        self.assertEqual([row["id"] for row in state["picks"]], [pick["id"]])

    def test_unsafe_link_is_rejected_even_when_unreadable_fallback_exists(self):
        store = MemoryStore()
        def private(url):
            raise ep.PickError("url_not_public")
        with self.assertRaises(ep.PickError) as caught:
            ep.write_change(store, {"action": "add", "url": "https://intranet.example/x", "title": "x"}, 0, now=NOW, fetch=private)
        self.assertEqual(caught.exception.code, "url_not_public")
        self.assertEqual(store.values, {})

    def test_corrupt_state_and_dedupe_key(self):
        store = MemoryStore()
        store.values[ep.PICKS_PATH] = {"schema_version": 1, "revision": 1, "picks": [{"id": "bad"}]}
        with self.assertRaises(StateError):
            ep.read_picks(store)
        self.assertEqual(ep.url_key("https://www.cnbc.com/a/b/?x=1#y"), ep.url_key("http://cnbc.com/a/b"))


class RenderTests(unittest.TestCase):
    def test_picks_section_in_both_languages(self):
        items = ep.edition_items([
            {**ep.new_pick(url=PAGE["url"], page=PAGE, note_zh="中文推荐语。", note_en="English note.", now=NOW)},
            ep.new_pick(url="https://www.wsj.com/x", page=None, title="WSJ headline", note_zh="只有中文。", now=NOW)])
        digest = {"title": "Lévy Quant Morning Briefing", "date": "2026-12-01", "cutoff": NOW.isoformat(),
                  "language": "en", "mode": "live", "coverage_warnings": [], "sections": [], "editor_picks": items}
        chinese = {**digest, "language": "zh-CN",
                   "editor_picks": [{**items[0], "title": "美国否认伊朗的说法"}, items[1]]}
        html, text = render_bilingual_digest(digest, chinese, [])
        english = text.split("简体中文版")[0]
        for expected in ("EDITOR'S PICKS", "- U.S. denies Iran claims", PAGE["description"], "Editor's note: English note.",
                         "- WSJ headline", "Headline only; open the original source for details.", "CNBC — " + PAGE["url"],
                         "quoted from each page as published"):
            self.assertIn(expected, english)
        self.assertNotIn("只有中文", english)
        for expected in ("编辑推荐", "- 美国否认伊朗的说法", "编辑推荐语: 中文推荐语。", "编辑推荐语: 只有中文。", "仅含标题；请打开原始来源了解详情。"):
            self.assertIn(expected, text)
        self.assertEqual(html.count('data-digest-block="editor-picks"'), 2)
        self.assertNotIn("<script", html)
        html, _ = render_digest({**digest, "editor_picks": [{**items[0], "url": "javascript:alert(1)"}]}, [])
        self.assertNotIn("editor-picks", html)


ENV = {"GITHUB_TOKEN": "offline-github-key", "STATE_ENCRYPTION_KEY": "A" * 43,
       "SPACE_ADMIN_TOKEN": "test_admin_token_" + "x" * 32, "DIGEST_PUBLIC_BASE_URL": "https://example.hf.space"}
AUTH = "Bearer " + ENV["SPACE_ADMIN_TOKEN"]


class SpaceTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore()
        self.app = space_app.SpaceApplication(ENV, store_factory=lambda: self.store)
        self.app._picks_fetch = ok_fetch

    def call(self, method, path, body=None, auth=AUTH):
        return self.app.handle_api(method, path, body, authorization=auth, client_id="c")

    def test_preview_add_list_delete_and_errors(self):
        status, preview = self.call("POST", "/api/admin/editor-picks/preview", {"url": PAGE["url"]})
        self.assertEqual((status, preview["status"], preview["page"]["title"]), (200, "ok", PAGE["title"]))
        self.app._picks_fetch = blocked_fetch
        self.assertEqual(self.call("POST", "/api/admin/editor-picks/preview", {"url": PAGE["url"]})[1],
                         {"status": "unreadable", "reason": "page_blocked"})
        self.app._picks_fetch = ok_fetch
        status, listing = self.call("GET", "/api/admin/editor-picks")
        self.assertEqual((listing["revision"], listing["picks"], listing["max_per_edition"]), (0, [], 5))
        status, saved = self.call("POST", "/api/admin/editor-picks", {"revision": 0, "change": {"action": "add", "url": PAGE["url"]}})
        self.assertEqual((saved["revision"], saved["picks"][0]["status"]), (1, "pending"))
        for body, code in (({"revision": 0, "change": {"action": "add", "url": PAGE["url"]}}, 409),
                           ({"revision": 1, "change": {"action": "add", "url": "http://x.com/"}}, 400),
                           ({"revision": 1, "change": {"action": "delete", "id": "pick-000000000000"}}, 404),
                           ({"revision": 1, "change": {}, "extra": 1}, 400)):
            with self.subTest(body=body), self.assertRaises(space_app.AppError) as caught:
                self.call("POST", "/api/admin/editor-picks", body)
            self.assertEqual(caught.exception.status, code)
        with self.assertRaises(space_app.AppError) as caught:
            self.call("POST", "/api/admin/editor-picks/preview", {"url": "http://x.com/"})
        self.assertEqual(caught.exception.status, 400)
        with self.assertRaises(space_app.AppError) as caught:
            self.call("GET", "/api/admin/editor-picks", auth=None)
        self.assertEqual(caught.exception.status, 401)
        status, saved = self.call("POST", "/api/admin/editor-picks",
                                  {"revision": 1, "change": {"action": "delete", "id": saved["picks"][0]["id"]}})
        self.assertEqual(saved["picks"], [])


if __name__ == "__main__":
    unittest.main()
