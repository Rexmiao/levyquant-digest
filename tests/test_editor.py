"""Offline provenance boundaries and mocked Gemini HTTP behavior."""

from copy import deepcopy
from io import BytesIO, StringIO
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from levyquant import editor as editor_module
from levyquant.editor import (
    FALLBACK_MODEL, _claude_schema,
    DEFAULT_MODEL, HEADLINE_ONLY_SUMMARY, EditorError, EditorValidationError, editor_to_digest,
    generate_editor, load_editor_schema, validate_editor, translate_digest, SECTION_IDS, SECTION_TITLES,
    TRANSLATION_ATTEMPTS, TRANSLATION_CHUNK_SIZE, GeneratedEditor, merge_editors,
)
from levyquant.render import render_digest


class EditorTests(unittest.TestCase):
    def setUp(self):
        self.quote = "Researchers compare linear methods using 120 observations."
        self.articles = [{
            "id": "art0001", "canonical_id": "canonical-example", "source": "Example research source",
            "title": "A method comparison", "summary": self.quote,
            "url": "https://example.org/paper?a=1&b=2", "published_at": "2026-11-25T06:00:00-05:00",
            "section": "quant_research",
        }]
        self.editor = {"sections": [{"id": "quant_research", "items": [{
            "title": "A method comparison", "summary": self.quote,
            "analysis": "Additional out-of-sample testing is needed.",
            "source_ids": ["art0001"], "evidence": [{"source_id": "art0001", "quote": self.quote}],
            "event_time": None,
        }]}]}
        self.key = "offline-test-key-do-not-log"

    def response(self, editor=None, *, raw_editor=None, finish="STOP"):
        output = raw_editor if raw_editor is not None else json.dumps(editor if editor is not None else self.editor)
        return BytesIO(json.dumps({"candidates": [{"finishReason": finish, "content": {"parts": [{"text": output}]}}]}).encode())

    def test_valid_excerpt_numbers_empty_sections_and_schema(self):
        self.editor["sections"].append({"id": "earnings", "items": []})
        report = validate_editor(self.editor, self.articles)
        self.assertTrue(report["valid"])
        self.assertFalse(report["fact_checked"])
        self.assertEqual(report["counts"]["accepted_items"], 1)
        self.assertEqual(len(report["editor_output"]["sections"]), 1)
        schema = load_editor_schema()
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(len(schema["properties"]["sections"]["items"]["properties"]["id"]["enum"]), 11)

    def test_merge_editors_keeps_group_items_drops_repeated_text_and_sums_metadata(self):
        second_quote = "A second paper studies momentum."
        self.articles.append({**self.articles[0], "id": "art0002", "title": "Momentum study", "summary": second_quote,
                              "url": "https://example.org/momentum"})
        item = self.editor["sections"][0]["items"][0]
        other = {**deepcopy(item), "title": "Momentum study", "summary": second_quote, "source_ids": ["art0002"],
                 "evidence": [{"source_id": "art0002", "quote": second_quote}]}
        first = GeneratedEditor({"sections": [{"id": "quant_research", "items": [deepcopy(item)]}]},
                                requests=2, discarded_items=1, discarded_error_codes=("unsupported_numeric_claim",))
        second = GeneratedEditor({"sections": [{"id": "geopolitics_macro", "items": [deepcopy(item)]},
                                               {"id": "quant_research", "items": [other]}]}, requests=1)
        merged = merge_editors([first, second], self.articles)
        self.assertEqual([section["id"] for section in merged["sections"]], ["quant_research"])
        self.assertEqual([entry["title"] for entry in merged["sections"][0]["items"]], ["A method comparison", "Momentum study"])
        self.assertEqual(merged.generation_metadata, {"requests": 3, "discarded_items": 2,
                         "discarded_error_codes": ("duplicate_item", "unsupported_numeric_claim")})
        broken = {"sections": [{"id": "quant_research", "items": [{**deepcopy(item), "source_ids": ["missing"]}]}]}
        with self.assertRaises(EditorValidationError):
            merge_editors([broken], self.articles)

    def test_merge_drops_a_second_item_citing_the_same_article_from_another_feed(self):
        # Same WSJ story from two feeds, differing only in ?mod=, lands in two groups.
        self.articles.append({**self.articles[0], "id": "art0002", "url": "https://example.org/paper?mod=rss_tech"})
        item = self.editor["sections"][0]["items"][0]
        repeat = {**deepcopy(item), "title": "Linear methods compared", "source_ids": ["art0002"],
                  "evidence": [{"source_id": "art0002", "quote": self.quote}]}
        first = GeneratedEditor({"sections": [{"id": "company_sector", "items": [deepcopy(item)]}]}, requests=1)
        second = GeneratedEditor({"sections": [{"id": "quant_research", "items": [repeat]}]}, requests=1)
        merged = merge_editors([first, second], self.articles)
        self.assertEqual([section["id"] for section in merged["sections"]], ["company_sector"])
        self.assertEqual(merged.generation_metadata["discarded_items"], 1)

    def test_analysis_about_the_inputs_is_removed_but_the_item_stays(self):
        for text in ("Only the headline is available; the magnitude is not supplied.",
                     "Guidance figures are omitted because they are not verified in structured upstream data.",
                     "Show-notes claims only; the audio was not reviewed.",
                     "Consistent with continued financial opening, per the excerpt."):
            self.editor["sections"][0]["items"][0]["analysis"] = text
            report = validate_editor(self.editor, self.articles)
            self.assertTrue(report["valid"])
            self.assertEqual(report["editor_output"]["sections"][0]["items"][0]["analysis"], "")
        self.editor["sections"][0]["items"][0]["analysis"] = "Additional out-of-sample testing is needed."
        kept = validate_editor(self.editor, self.articles)["editor_output"]["sections"][0]["items"][0]
        self.assertEqual(kept["analysis"], "Additional out-of-sample testing is needed.")

    def test_repair_that_returns_fewer_items_keeps_the_salvaged_first_draft(self):
        bad = deepcopy(self.editor["sections"][0]["items"][0])
        bad.update(title="An unsupported figure", summary="The method uses 999 observations.")
        first = {"sections": [{"id": "quant_research", "items": [deepcopy(self.editor["sections"][0]["items"][0]), bad]}]}
        for repaired in ({"sections": []}, {"sections": [{"id": "quant_research", "items": [bad]}]}):
            with self.subTest(repaired=repaired):
                with patch("levyquant.editor._OPEN", side_effect=[self.response(first), self.response(repaired)]) as opened:
                    result = generate_editor(self.articles, api_key=self.key, prompt="Digest")
                self.assertEqual(opened.call_count, 2)
                self.assertEqual([item["title"] for item in result["sections"][0]["items"]], ["A method comparison"])
                self.assertEqual(result.generation_metadata["discarded_items"], 1)
        with patch("levyquant.editor._OPEN", side_effect=[self.response(first), self.response(self.editor)]):
            result = generate_editor(self.articles, api_key=self.key, prompt="Digest")
        self.assertEqual(result.generation_metadata["discarded_items"], 0)  # equal size: the repair wins

    def test_english_edition_rejects_chinese_prose_but_keeps_original_titles_and_quotes(self):
        item = self.editor["sections"][0]["items"][0]
        for change in ({"title": "方法比较"}, {"summary": "研究人员比较了线性方法。"},
                       {"analysis": "需要更多样本外测试。"}):
            with self.subTest(change=change):
                candidate = deepcopy(self.editor)
                candidate["sections"][0]["items"][0].update(change)
                report = validate_editor(candidate, self.articles)
                self.assertFalse(report["valid"])
                self.assertIn("non_english_text", {error["code"] for error in report["errors"]})
        self.articles[0]["title"] = "线性方法比较"
        item.update(title="线性方法比较", analysis="The authors call it “稳健方法” in their abstract.")
        self.assertTrue(validate_editor(self.editor, self.articles)["valid"])

    def test_headline_only_source_cannot_be_expanded_into_inferred_detail(self):
        title = "Example Company announces a research partnership"
        self.articles[0].update(title=title, summary="", content=title,
                                media_type="headline_only", content_scope="search_headline_and_link")
        item = self.editor["sections"][0]["items"][0]
        item.update(title=title, summary=HEADLINE_ONLY_SUMMARY, analysis="",
                    evidence=[{"source_id": "art0001", "quote": title}])
        self.assertTrue(validate_editor(self.editor, self.articles)["valid"])
        for change in ({"title": "Example Company acquires a research business"},
                       {"summary": "The deal adds new factories and customers."},
                       {"analysis": "This caused the stock to rise."}):
            with self.subTest(change=change):
                candidate = deepcopy(self.editor)
                candidate["sections"][0]["items"][0].update(change)
                report = validate_editor(candidate, self.articles)
                self.assertFalse(report["valid"])
                self.assertIn("headline_only_expansion", {issue["code"] for issue in report["errors"]})

    def test_headline_only_display_does_not_relax_financial_evidence_checks(self):
        title = "Example Company price target rises to $100"
        self.articles[0].update(title=title, summary="", content=title, media_type="headline_only")
        item = self.editor["sections"][0]["items"][0]
        item.update(title=title, summary=HEADLINE_ONLY_SUMMARY, analysis="",
                    evidence=[{"source_id": "art0001", "quote": title}])
        report = validate_editor(self.editor, self.articles)
        self.assertFalse(report["valid"])
        self.assertIn("financial_value_not_upstream_verified", {issue["code"] for issue in report["errors"]})

    def test_unrepaired_headline_expansion_is_omitted_without_losing_valid_research(self):
        title = "Example Company announces a research partnership"
        headline = {**self.articles[0], "id": "headline1", "title": title, "summary": "", "content": title,
                    "media_type": "headline_only", "content_scope": "search_headline_and_link"}
        candidate = deepcopy(self.editor)
        candidate["sections"].append({"id": "company_sector", "items": [{
            "title": title, "summary": "An unsupported expansion detail.", "analysis": "",
            "source_ids": ["headline1"], "evidence": [{"source_id": "headline1", "quote": title}],
            "event_time": None}]})
        with patch("levyquant.editor._OPEN", side_effect=[self.response(candidate), self.response(candidate)]) as opened:
            result = generate_editor(self.articles + [headline], api_key=self.key, prompt="A sectioned digest.")
        self.assertEqual(opened.call_count, 2)
        self.assertEqual(result, self.editor)
        self.assertEqual(result.generation_metadata["discarded_items"], 1)
        self.assertIn("headline_only_expansion", result.generation_metadata["discarded_error_codes"])

    def test_unknown_source_model_url_and_unquoted_number_block(self):
        for change, expected in [
            ({"source_ids": ["unknown"]}, "unknown_or_missing_source"),
            ({"summary": "Read https://invented.example/story"}, "model_url_not_allowed"),
            ({"summary": "Researchers used 999 observations."}, "unsupported_numeric_claim"),
            ({"url": "https://invented.example/story"}, "unexpected_field"),
        ]:
            with self.subTest(expected=expected):
                editor = deepcopy(self.editor)
                editor["sections"][0]["items"][0].update(change)
                report = validate_editor(editor, self.articles)
                self.assertFalse(report["valid"])
                self.assertIn(expected, {error["code"] for error in report["errors"]})

    def test_financial_number_requires_trusted_upstream_record(self):
        quote = "Revenue was $12 million."
        self.articles[0]["summary"] = quote
        item = self.editor["sections"][0]["items"][0]
        item.update(title="Quarterly disclosure", summary=quote,
                    evidence=[{"source_id": "art0001", "quote": quote}])
        report = validate_editor(self.editor, self.articles)
        self.assertFalse(report["valid"])
        self.assertIn("financial_value_not_upstream_verified", {error["code"] for error in report["errors"]})
        self.assertFalse(report["fact_checked"])
        self.articles[0]["verified_numbers"] = [{"value": "$12 million", "currency": "USD", "unit": "million", "evidence": quote}]
        self.assertTrue(validate_editor(self.editor, self.articles)["valid"])

    def test_time_window_preserved_and_cannot_be_refined_to_january_first(self):
        quote = "A release is planned for Q1 2027."
        self.articles[0]["summary"] = quote
        event = {"value": "2027-Q1", "precision": "quarter", "status": "estimated"}
        self.articles[0]["event_time"] = {**event, "evidence": quote}
        section = self.editor["sections"][0]
        section["id"] = "watchlist"
        section["items"][0].update(title="A proposed release", summary=quote, event_time=event,
                                   evidence=[{"source_id": "art0001", "quote": quote}])
        self.assertTrue(validate_editor(self.editor, self.articles)["valid"])
        digest = editor_to_digest(self.editor, self.articles, date="2026-11-25", cutoff="2026-11-25T07:00:00-05:00")
        self.assertIn("2027-Q1", digest["sections"][0]["items"][0]["summary"])
        self.assertNotIn("2027-01-01", digest["sections"][0]["items"][0]["summary"])
        section["id"] = "upcoming_events"
        section["items"][0]["event_time"] = {"value": "2027-01-01", "precision": "day", "status": "confirmed"}
        report = validate_editor(self.editor, self.articles)
        self.assertFalse(report["valid"])
        self.assertIn("event_time_not_upstream_verified", {error["code"] for error in report["errors"]})

    def test_event_date_and_time_preserve_their_verified_precision(self):
        section = self.editor["sections"][0]
        section["id"] = "upcoming_events"
        for value, precision, displayed in (
            ("2026-11-26T01:30:00Z", "datetime", "2026-11-25 20:30 EST"),
            ("2026-11-26", "day", "2026-11-26"),
        ):
            with self.subTest(precision=precision):
                event = {"value": value, "precision": precision, "status": "confirmed"}
                self.articles[0]["event_time"] = {**event, "evidence": self.quote}
                section["items"][0]["event_time"] = event
                digest = editor_to_digest(self.editor, self.articles, date="2026-11-25", cutoff="2026-11-25T12:00:00Z")
                self.assertEqual(digest["sections"][0]["items"][0]["event_time"]["value"], value)
                for output in render_digest(digest, self.articles):
                    self.assertIn(f"{displayed} · {precision} · confirmed", output)

    def test_demo_adapter_is_unsendable_and_renderer_escapes_html(self):
        self.editor["sections"][0]["items"][0]["title"] = '<script>alert("unsafe")</script>'
        self.articles[0]["source"] = "<b>Publisher</b>"
        digest = editor_to_digest(self.editor, self.articles, date="YYYY-MM-DD", cutoff="pending", mode="demo")
        self.assertFalse(digest["send_allowed"])
        html, text = render_digest(digest, self.articles)
        self.assertIn("DEMO TEMPLATE / NOT LIVE NEWS / DO NOT SEND", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)
        self.assertNotIn("<b>Publisher</b>", html)
        self.assertIn("Editorial analysis:", text)
        self.assertIn("a=1&amp;b=2", html)
        with self.assertRaises(EditorError):
            editor_to_digest({"sections": []}, self.articles, date="2026-11-25", cutoff="2026-11-25T07:00:00-05:00")

    def test_gemini_request_uses_header_schema_cap_and_public_context_only(self):
        articles = deepcopy(self.articles)
        articles[0]["unrelated_private_field"] = "private-value-never-send"
        articles[0].update(content_scope="official_abstract", media_type="research", date_basis="published",
                           audio_url="https://example.org/unrequested-audio.mp3")
        history = [{"title": "Prior topic", "source_ids": ["old"], "recipient": "private@example.org", "smtp_password": "private-password"}]
        with patch("levyquant.editor._OPEN", return_value=self.response()) as opened:
            result = generate_editor(articles, api_key=self.key, prompt="English digest; preserve Chinese titles.", history=history, max_output_tokens=4096)
        self.assertEqual(result, self.editor)
        self.assertEqual(opened.call_count, 1)
        req = opened.call_args.args[0]
        self.assertIn(DEFAULT_MODEL + ":generateContent", req.full_url)
        self.assertNotIn(self.key, req.full_url)
        self.assertEqual(req.get_header("X-goog-api-key"), self.key)
        body_text = req.data.decode()
        self.assertNotIn(self.key, body_text)
        self.assertNotIn("private@example.org", body_text)
        self.assertNotIn("private-password", body_text)
        self.assertNotIn("private-value-never-send", body_text)
        self.assertNotIn("unrequested-audio.mp3", body_text)
        body = json.loads(body_text)
        source = json.loads(body["contents"][0]["parts"][0]["text"])["articles"][0]
        self.assertEqual(source["content_scope"], "official_abstract")
        self.assertEqual(source["media_type"], "research")
        self.assertEqual(source["date_basis"], "published")
        instructions = body["systemInstruction"]["parts"][0]["text"]
        self.assertIn("not audio or a transcript", instructions)
        self.assertIn("not a full paper or a replication", instructions)
        self.assertIn("not independently verified full-article evidence", " ".join(instructions.split()))
        self.assertEqual(body["generationConfig"]["maxOutputTokens"], 4096)
        self.assertEqual(body["generationConfig"]["responseMimeType"], "application/json")
        self.assertIn("responseJsonSchema", body["generationConfig"])
        self.assertNotIn("tools", body)
        self.assertNotIn("cachedContent", body)

    def test_one_repair_request_and_never_a_third(self):
        with patch("levyquant.editor._OPEN", side_effect=[self.response(raw_editor="not JSON"), self.response()]) as opened:
            result = generate_editor(self.articles, api_key=self.key, prompt="Digest")
        self.assertEqual(result, self.editor)
        self.assertEqual(opened.call_count, 2)
        repair = json.loads(opened.call_args.args[0].data)
        self.assertEqual(len(repair["contents"]), 3)
        invalid = deepcopy(self.editor)
        invalid["sections"][0]["items"][0]["source_ids"] = ["missing"]
        with patch("levyquant.editor._OPEN", side_effect=[self.response(invalid), self.response(invalid)]) as opened:
            with self.assertRaises(EditorValidationError):
                generate_editor(self.articles, api_key=self.key, prompt="Digest")
        self.assertEqual(opened.call_count, 2)

    def http_error(self, status):
        return HTTPError("https://generativelanguage.googleapis.com/", status,
                         "reason " + self.key, None, BytesIO(("provider-body " + self.key).encode()))

    def test_http_client_errors_never_leak_body_retry_or_trigger_fallback(self):
        for status in (400, 401, 403, 429):
            with self.subTest(status=status):
                with patch("levyquant.editor._OPEN", side_effect=self.http_error(status)) as opened, \
                        patch("levyquant.editor.time.sleep") as sleep:
                    with self.assertRaises(EditorError) as captured:
                        generate_editor(self.articles, api_key=self.key, prompt="Digest")
                self.assertEqual(opened.call_count, 1)
                sleep.assert_not_called()
                self.assertIn("HTTP " + str(status), str(captured.exception))
                self.assertEqual(captured.exception.error_code, "model_http_error")
                self.assertEqual(captured.exception.http_status, status)
                self.assertNotIn(self.key, str(captured.exception))
                self.assertNotIn("provider-body", str(captured.exception))

    def test_transient_http_retry_uses_same_request_and_shared_budget(self):
        for status in (500, 502, 503, 504):
            with self.subTest(status=status):
                with patch("levyquant.editor._OPEN", side_effect=[self.http_error(status), self.response()]) as opened, \
                        patch("levyquant.editor.time.sleep") as sleep:
                    result = generate_editor(self.articles, api_key=self.key, prompt="Digest")
                self.assertEqual(result, self.editor)
                self.assertEqual(result.generation_metadata["requests"], 2)
                self.assertEqual(opened.call_count, 2)
                sleep.assert_called_once_with(2)
                first, second = (call.args[0] for call in opened.call_args_list)
                self.assertEqual(first.full_url, second.full_url)
                self.assertEqual(first.data, second.data)
                self.assertEqual(first.header_items(), second.header_items())
                self.assertEqual(len(json.loads(second.data)["contents"]), 1)

    def test_second_http_failure_exhausts_retry_or_repair_budget(self):
        for first_failure in ("transient", "validation"):
            with self.subTest(first_failure=first_failure):
                first = self.http_error(503) if first_failure == "transient" else self.response(raw_editor="invalid JSON")
                with patch("levyquant.editor._OPEN", side_effect=[first, self.http_error(502)]) as opened, \
                        patch("levyquant.editor.time.sleep") as sleep:
                    with self.assertRaises(EditorError) as captured:
                        generate_editor(self.articles, api_key=self.key, prompt="Digest")
                self.assertEqual(opened.call_count, 2)
                self.assertEqual(captured.exception.error_code, "model_http_error")
                self.assertEqual(captured.exception.http_status, 502)
                self.assertNotIn(self.key, str(captured.exception))
                if first_failure == "transient":
                    sleep.assert_called_once_with(2)
                else:
                    sleep.assert_not_called()

    def test_output_after_transient_retry_uses_existing_survivor_rules_without_third_request(self):
        for defect in ("mixed_items", "all_items_invalid", "schema", "unknown_source"):
            with self.subTest(defect=defect):
                output = deepcopy(self.editor)
                bad = deepcopy(output["sections"][0]["items"][0])
                bad.update(title="Unsupported sample size", summary="Researchers used 999 observations.")
                output["sections"][0]["items"].append(bad)
                if defect == "all_items_invalid":
                    output["sections"][0]["items"] = [bad]
                elif defect == "schema":
                    output["unexpected"] = "not allowed"
                elif defect == "unknown_source":
                    bad["source_ids"] = ["unknown"]
                with patch("levyquant.editor._OPEN", side_effect=[self.http_error(503), self.response(output)]) as opened, \
                        patch("levyquant.editor.time.sleep") as sleep:
                    if defect == "mixed_items":
                        result = generate_editor(self.articles, api_key=self.key, prompt="Digest")
                        self.assertEqual(result, self.editor)
                        self.assertTrue(validate_editor(result, self.articles)["valid"])
                        self.assertEqual(result.generation_metadata["requests"], 2)
                        self.assertEqual(result.generation_metadata["discarded_items"], 1)
                    else:
                        with self.assertRaises(EditorValidationError):
                            generate_editor(self.articles, api_key=self.key, prompt="Digest")
                self.assertEqual(opened.call_count, 2)
                sleep.assert_called_once_with(2)

    def test_after_one_repair_omit_only_bad_items_and_keep_every_valid_item(self):
        articles, good_items = [], []
        for number, title in enumerate(("Linear estimates", "Tree estimates", "Temporal validation",
                                        "Sample selection", "Model stability", "Forecast comparison"), 1):
            source_id = f"art{number:04d}"
            quote = "Researchers examine " + title.lower() + "."
            articles.append({**self.articles[0], "id": source_id, "title": title, "summary": quote,
                             "url": f"https://example.org/paper/{number}"})
            good_items.append({"title": title, "summary": quote, "analysis": "",
                               "source_ids": [source_id], "evidence": [{"source_id": source_id, "quote": quote}],
                               "event_time": None})
        bad_number = deepcopy(good_items[0])
        bad_number.update(title="Unsupported sample size", summary="Researchers used 999 observations.")
        bad_date = deepcopy(good_items[1])
        bad_date.update(title="Unsupported exact date", summary="An update is expected January 1, 2027.")
        output = {"sections": [
            {"id": "quant_research", "items": [good_items[0], bad_number, *good_items[1:]]},
            {"id": "geopolitics_macro", "items": [bad_date]},
        ]}
        original = deepcopy(output)
        with patch("levyquant.editor._OPEN", side_effect=[self.response(output), self.response(output)]) as opened:
            result = generate_editor(articles, api_key=self.key, prompt="Digest")
        self.assertEqual(opened.call_count, 2)
        self.assertEqual(output, original)
        self.assertEqual(result, {"sections": [{"id": "quant_research", "items": good_items}]})
        self.assertTrue(validate_editor(result, articles)["valid"])
        self.assertEqual(result.generation_metadata["requests"], 2)
        self.assertEqual(result.generation_metadata["discarded_items"], 2)
        self.assertIn("unsupported_precise_date", result.generation_metadata["discarded_error_codes"])
        self.assertIn("unsupported_numeric_claim", result.generation_metadata["discarded_error_codes"])
        self.assertEqual(set(json.loads(json.dumps(result))), {"sections"})
        snapshot = result.generation_metadata
        snapshot["discarded_items"] = 999
        self.assertEqual(result.generation_metadata["discarded_items"], 2)
        with self.assertRaises(AttributeError):
            result.generation_metadata = {}
        digest = editor_to_digest(result, articles, date="2026-11-25", cutoff="2026-11-25T07:00:00-05:00",
                                  coverage_warnings=["Existing source coverage notice."])
        self.assertEqual(len(digest["sections"][0]["items"]), 6)
        self.assertEqual(digest["editor_generation"]["discarded_items"], 2)
        self.assertEqual(digest["coverage_warnings"][0], "Existing source coverage notice.")
        self.assertTrue(any("Excluded 2 editorial items" in notice for notice in digest["coverage_warnings"]))

    def test_all_invalid_items_still_fail_after_two_requests(self):
        invalid = deepcopy(self.editor)
        invalid["sections"][0]["items"][0]["summary"] = "Researchers used 999 observations."
        with patch("levyquant.editor._OPEN", side_effect=[self.response(invalid), self.response(invalid)]) as opened:
            with self.assertRaises(EditorValidationError) as captured:
                generate_editor(self.articles, api_key=self.key, prompt="Digest")
        self.assertEqual(opened.call_count, 2)
        self.assertIn("unsupported_numeric_claim", str(captured.exception))

    def test_schema_and_unknown_source_errors_are_fatal_even_with_good_items(self):
        for defect in ("item_schema", "top_level_schema", "unknown_source", "duplicate_section"):
            with self.subTest(defect=defect):
                invalid = deepcopy(self.editor)
                bad = deepcopy(invalid["sections"][0]["items"][0])
                bad["title"] = "A separate item"
                if defect == "item_schema":
                    bad["extra_field"] = "not allowed"
                elif defect == "unknown_source":
                    bad["source_ids"] = ["missing"]
                invalid["sections"][0]["items"].append(bad)
                if defect == "top_level_schema":
                    invalid["extra_field"] = "not allowed"
                elif defect == "duplicate_section":
                    invalid["sections"].append(deepcopy(invalid["sections"][0]))
                with patch("levyquant.editor._OPEN", side_effect=[self.response(invalid), self.response(invalid)]) as opened:
                    with self.assertRaises(EditorValidationError):
                        generate_editor(self.articles, api_key=self.key, prompt="Digest")
                self.assertEqual(opened.call_count, 2)
        unsafe_articles = deepcopy(self.articles)
        unsafe_articles[0]["url"] = "javascript:alert(1)"
        with patch("levyquant.editor._OPEN") as opened:
            with self.assertRaises(EditorValidationError):
                generate_editor(unsafe_articles, api_key=self.key, prompt="Digest")
        self.assertEqual(opened.call_count, 0)

    def test_invalid_or_unresolvable_item_error_paths_are_not_salvaged(self):
        invalid = deepcopy(self.editor)
        bad = deepcopy(invalid["sections"][0]["items"][0])
        bad.update(title="Unsupported sample size", summary="Researchers used 999 observations.")
        invalid["sections"][0]["items"].append(bad)
        for wrong_path in ("editor_output.sections[0]", "editor_output.sections[99].items[0]",
                           "editor_output.sections[0].items[99]"):
            with self.subTest(path=wrong_path):
                def unresolvable_report(editor, articles):
                    report = validate_editor(editor, articles)
                    for issue in report["errors"]:
                        issue["path"] = wrong_path
                    return report
                with patch("levyquant.editor.validate_editor", side_effect=unresolvable_report), \
                        patch("levyquant.editor._OPEN", side_effect=[self.response(invalid), self.response(invalid)]) as opened:
                    with self.assertRaises(EditorValidationError):
                        generate_editor(self.articles, api_key=self.key, prompt="Digest")
                self.assertEqual(opened.call_count, 2)

    def test_network_error_and_truncated_generation_stop_without_repair(self):
        for failure in (URLError(self.key), TimeoutError(self.key)):
            with self.subTest(failure=type(failure).__name__):
                with patch("levyquant.editor._OPEN", side_effect=failure) as opened, \
                        patch("levyquant.editor.time.sleep") as sleep:
                    with self.assertRaises(EditorError) as captured:
                        generate_editor(self.articles, api_key=self.key, prompt="Digest")
                self.assertNotIn(self.key, str(captured.exception))
                self.assertEqual(captured.exception.error_code, "model_network_error")
                self.assertIsNone(captured.exception.http_status)
                self.assertEqual(opened.call_count, 1)
                sleep.assert_not_called()
        with patch("levyquant.editor._OPEN", return_value=self.response(finish="MAX_TOKENS")) as opened:
            with self.assertRaises(EditorError) as captured:
                generate_editor(self.articles, api_key=self.key, prompt="Digest")
        self.assertEqual(captured.exception.error_code, "incomplete_generation")
        self.assertIsNone(captured.exception.http_status)
        self.assertEqual(opened.call_count, 1)

    def test_env_key_and_preflight_configuration_fail_without_http(self):
        with patch.dict("os.environ", {"GEMINI_API_KEY": self.key}), patch("levyquant.editor._OPEN", return_value=self.response()) as opened:
            self.assertEqual(generate_editor(self.articles, prompt="Digest"), self.editor)
            self.assertEqual(opened.call_count, 1)
        with patch.dict("os.environ", {}, clear=True), patch("levyquant.editor._OPEN") as opened:
            with self.assertRaises(EditorError):
                generate_editor(self.articles, prompt="Digest")
            with self.assertRaises(EditorError):
                generate_editor(self.articles, api_key=self.key, model="gemini-../?key=bad", prompt="Digest")
            with self.assertRaises(EditorError):
                generate_editor(self.articles, api_key=self.key, max_output_tokens=99999, prompt="Digest")
            self.assertEqual(opened.call_count, 0)


class _FakeClaude:
    """Records Messages requests and replays scripted replies (or raises)."""

    def __init__(self, replies):
        self.replies, self.requests, self.factory_calls = list(replies), [], []
        self.messages = self

    def factory(self, api_key, timeout):
        self.factory_calls.append((api_key, timeout))
        return self

    def create(self, **kwargs):
        self.requests.append(deepcopy(kwargs))
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        stop_reason, text = reply if isinstance(reply, tuple) else ("end_turn", reply)
        return SimpleNamespace(stop_reason=stop_reason, content=[SimpleNamespace(type="text", text=text)])


class ClaudeFallbackTests(unittest.TestCase):
    def setUp(self):
        base = EditorTests()
        base.setUp()
        self.articles, self.editor, self.key = base.articles, base.editor, base.key
        self.response, self.http_error = base.response, base.http_error
        self.fallback_key = "offline-fallback-key-do-not-log"
        patcher = patch.multiple(editor_module, FALLBACK_API_KEY=self.fallback_key, _gemini_paused_until=None)
        patcher.start()
        self.addCleanup(patcher.stop)

    def fake(self, replies):
        fake = _FakeClaude(replies)
        patcher = patch.object(editor_module, "_ANTHROPIC_CLIENT", fake.factory)
        patcher.start()
        self.addCleanup(patcher.stop)
        return fake

    def test_rejected_gemini_key_uses_claude_and_pauses_gemini(self):
        fake = self.fake([json.dumps(self.editor), json.dumps(self.editor)])
        with patch("levyquant.editor._OPEN", side_effect=self.http_error(403)) as opened, \
                patch("levyquant.editor.time.sleep"), patch("sys.stderr", new_callable=StringIO) as log:
            first = generate_editor(self.articles, api_key=self.key, prompt="Digest")
            second = generate_editor(self.articles, api_key=self.key, prompt="Digest")
        self.assertEqual(first, self.editor)
        self.assertEqual(second, self.editor)
        self.assertEqual(opened.call_count, 1)  # paused after the 403: the second call skips Gemini
        self.assertEqual(len(fake.requests), 2)
        self.assertEqual(fake.factory_calls[0][0], self.fallback_key)
        sent = fake.requests[0]
        self.assertEqual(sent["model"], FALLBACK_MODEL)
        self.assertEqual(sent["thinking"], {"type": "disabled"})
        self.assertIn("Digest", sent["system"])
        self.assertEqual([message["role"] for message in sent["messages"]], ["user"])
        schema = sent["output_config"]["format"]["schema"]
        self.assertEqual(sent["output_config"]["format"]["type"], "json_schema")
        self.assertNotIn("$schema", schema)
        self.assertFalse(schema["additionalProperties"])
        self.assertIn("using fallback " + FALLBACK_MODEL, log.getvalue())
        for secret in (self.key, self.fallback_key):
            self.assertNotIn(secret, log.getvalue())

    def test_transient_gemini_failure_falls_back_without_pausing(self):
        fake = self.fake([json.dumps(self.editor)])
        with patch("levyquant.editor._OPEN", side_effect=[self.http_error(502), self.response()]) as opened, \
                patch("levyquant.editor.time.sleep"), patch("sys.stderr", new_callable=StringIO):
            self.assertEqual(generate_editor(self.articles, api_key=self.key, prompt="Digest"), self.editor)
            self.assertEqual(generate_editor(self.articles, api_key=self.key, prompt="Digest"), self.editor)
        self.assertEqual(opened.call_count, 2)
        self.assertEqual(len(fake.requests), 1)

    def test_fallback_output_gets_the_same_validation_and_repair(self):
        invalid = deepcopy(self.editor)
        invalid["sections"][0]["items"][0]["summary"] = "The method uses 999 observations."
        fake = self.fake([json.dumps(invalid), json.dumps(self.editor)])
        with patch("levyquant.editor._OPEN", side_effect=self.http_error(401)) as opened, \
                patch("sys.stderr", new_callable=StringIO):
            result = generate_editor(self.articles, api_key=self.key, prompt="Digest")
        self.assertEqual(result, self.editor)
        self.assertEqual(opened.call_count, 1)
        repair = fake.requests[1]["messages"]
        self.assertEqual([message["role"] for message in repair], ["user", "assistant", "user"])
        self.assertEqual(repair[1]["content"], json.dumps(invalid))

    def test_claude_failures_are_sanitized_editor_errors(self):
        leaky = Exception("provider-body " + self.fallback_key)
        leaky.status_code = 529
        cases = [(leaky, "model_http_error", 529), (("refusal", ""), "no_usable_candidate", None),
                 (("max_tokens", "{"), "incomplete_generation", None), ("   ", "empty_editorial_output", None)]
        payload = {"contents": [{"role": "user", "parts": [{"text": "x"}]}], "generationConfig": {"maxOutputTokens": 256}}
        for reply, code, status in cases:
            with self.subTest(code=code):
                self.fake([reply])
                with self.assertRaises(EditorError) as captured:
                    editor_module._request_claude(payload, self.fallback_key, FALLBACK_MODEL, 30)
                self.assertEqual(captured.exception.error_code, code)
                self.assertEqual(captured.exception.http_status, status)
                self.assertNotIn(self.fallback_key, str(captured.exception))
                self.assertNotIn("provider-body", str(captured.exception))

    def test_failed_fallback_reraises_gemini_error_and_does_not_pause(self):
        leaky = Exception("provider-body " + self.fallback_key)
        leaky.status_code = 400  # e.g. an unfunded account
        self.fake([leaky])
        with patch("levyquant.editor._OPEN", side_effect=self.http_error(403)), \
                patch("sys.stderr", new_callable=StringIO) as log:
            with self.assertRaises(EditorError) as captured:
                generate_editor(self.articles, api_key=self.key, prompt="Digest")
        self.assertEqual(captured.exception.http_status, 403)  # Gemini's error, not Claude's
        self.assertIsNone(editor_module._gemini_paused_until)
        self.assertIn("fallback failed (model_http_error, HTTP 400)", log.getvalue())
        self.assertNotIn(self.fallback_key, log.getvalue())

    def test_gemini_5xx_retry_still_runs_when_fallback_fails(self):
        failing = Exception("down")
        failing.status_code = 529
        self.fake([failing])
        with patch("levyquant.editor._OPEN", side_effect=[self.http_error(503), self.response()]) as opened, \
                patch("levyquant.editor.time.sleep") as sleep, patch("sys.stderr", new_callable=StringIO):
            result = generate_editor(self.articles, api_key=self.key, prompt="Digest")
        self.assertEqual(result, self.editor)
        self.assertEqual(opened.call_count, 2)
        sleep.assert_called_once_with(2)

    def test_paused_gemini_is_tried_again_when_fallback_fails(self):
        failing = Exception("no credit")
        failing.status_code = 400
        self.fake([failing])
        editor_module._gemini_paused_until = editor_module.time.monotonic() + 600
        with patch("levyquant.editor._OPEN", return_value=self.response()) as opened, \
                patch("sys.stderr", new_callable=StringIO):
            self.assertEqual(generate_editor(self.articles, api_key=self.key, prompt="Digest"), self.editor)
        self.assertEqual(opened.call_count, 1)
        self.assertIsNone(editor_module._gemini_paused_until)

    def test_gemini_timeout_pauses_only_after_fallback_succeeds(self):
        fake = self.fake([json.dumps(self.editor), json.dumps(self.editor)])
        with patch("levyquant.editor._OPEN", side_effect=TimeoutError("slow")) as opened, \
                patch("sys.stderr", new_callable=StringIO):
            generate_editor(self.articles, api_key=self.key, prompt="Digest")
            generate_editor(self.articles, api_key=self.key, prompt="Digest")
        self.assertEqual(opened.call_count, 1)
        self.assertEqual(len(fake.requests), 2)

    def test_transient_5xx_does_not_pause_gemini(self):
        self.fake([json.dumps(self.editor)])
        with patch("levyquant.editor._OPEN", side_effect=self.http_error(503)), \
                patch("sys.stderr", new_callable=StringIO):
            generate_editor(self.articles, api_key=self.key, prompt="Digest")
        self.assertIsNone(editor_module._gemini_paused_until)

    def test_no_fallback_key_keeps_the_old_behavior(self):
        fake = self.fake([])
        editor_module.FALLBACK_API_KEY = ""
        with patch("levyquant.editor._OPEN", side_effect=self.http_error(403)) as opened:
            with self.assertRaises(EditorError) as captured:
                generate_editor(self.articles, api_key=self.key, prompt="Digest")
        self.assertEqual(captured.exception.http_status, 403)
        self.assertEqual(opened.call_count, 1)
        self.assertEqual(fake.requests, [])
        self.assertIsNone(editor_module._gemini_paused_until)

    def test_translation_requests_fall_back_too(self):
        digest = {"language": "en", "title": "Lévy Quant Daily", "coverage_warnings": [], "sections": [{
            "id": "quant_research", "title": "QUANT RESEARCH", "items": [{
                "title": "Momentum study", "summary": "Returns rose 5% in the sample.",
                "analysis": "More testing is needed.", "source_ids": ["s"], "evidence": [], "event_time": None}]}]}
        translations = {"s0.i0.title": "动量研究", "s0.i0.summary": "样本中收益上升了5%。",
                        "s0.i0.analysis": "仍需更多测试。"}
        fake = self.fake([json.dumps({"translations": translations})])
        with patch("levyquant.editor._OPEN", side_effect=self.http_error(429)), \
                patch("sys.stderr", new_callable=StringIO):
            result = translate_digest(digest, api_key=self.key, model=DEFAULT_MODEL, max_output_tokens=4096)
        item = result["sections"][0]["items"][0]
        self.assertEqual((item["title"], item["summary"]), ("动量研究", "样本中收益上升了5%。"))
        schema = fake.requests[0]["output_config"]["format"]["schema"]
        self.assertEqual(sorted(schema["properties"]["translations"]["required"]), sorted(translations))

    def test_claude_schema_drops_unsupported_keywords_only(self):
        schema = {"$schema": "x", "type": "object", "properties": {
            "pattern": {"type": "string", "minLength": 1, "pattern": "^a", "format": "date"},
            "rows": {"type": "array", "maxItems": 3, "items": {"type": "object", "properties": {}}},
            "pick": {"oneOf": [{"type": "integer", "minimum": 0}, {"type": "null"}]}}}
        result = _claude_schema(schema)
        self.assertEqual(result["properties"]["pattern"], {"type": "string", "format": "date"})
        self.assertEqual(result["properties"]["rows"]["items"], {"type": "object", "properties": {}, "additionalProperties": False})
        self.assertEqual(result["properties"]["pick"], {"anyOf": [{"type": "integer"}, {"type": "null"}]})
        self.assertFalse(result["additionalProperties"])
        self.assertNotIn("$schema", result)
        self.assertIn("minLength", schema["properties"]["pattern"])  # the input is not modified

    def test_daily_run_sets_and_restores_the_fallback_key(self):
        from levyquant import daily
        seen = {}

        def fake_run(*args, **kwargs):
            seen["key"] = editor_module.FALLBACK_API_KEY
            editor_module._gemini_paused_until = 123.0
            return {"status": "ok"}
        editor_module.FALLBACK_API_KEY = "before"
        with patch.object(daily, "_run", side_effect=fake_run):
            daily.run({}, "preview", {"ANTHROPIC_API_KEY": "from-env"}, None)
            self.assertEqual(seen["key"], "from-env")
            self.assertEqual(editor_module.FALLBACK_API_KEY, "before")
            self.assertIsNone(editor_module._gemini_paused_until)
            daily.run({}, "preview", {}, None)
            self.assertEqual(seen["key"], "")


class TranslationFallbackTests(unittest.TestCase):
    def digest(self, count):
        items = [{"title": f"Item {n}", "summary": f"Revenue rose {n}.5% to $1{n} billion.",
                  "analysis": "Further testing remains necessary.", "source_ids": ["s"],
                  "evidence": [], "event_time": None} for n in range(count)]
        return {"language": "en", "title": "Lévy Quant Morning Briefing", "edition": "Morning Edition",
                "date": "2026-12-01", "cutoff": "2026-12-01T05:00:00Z", "mode": "live",
                "sections": [{"id": "quant_research", "title": "QUANT RESEARCH", "items": items}], "coverage_warnings": []}

    def responder(self, bad_keys):
        def answer(payload, *args):
            texts = json.loads(payload["contents"][0]["parts"][0]["text"])["texts"]
            out = {}
            for key, text in texts.items():
                if key in bad_keys:
                    out[key] = "收入大增。"  # drops every figure
                elif key.endswith(".title"):
                    out[key] = "条目" + text.split()[-1]
                elif key.endswith(".summary"):
                    out[key] = "收入" + text[len("Revenue rose "):]
                else:
                    out[key] = "仍需进一步测试。"
            return json.dumps({"translations": out}, ensure_ascii=False)
        return answer

    def test_a_few_stubborn_texts_keep_their_english_source(self):
        digest = self.digest(4)
        with patch("levyquant.editor._request_model", side_effect=self.responder({"s0.i1.summary"})) as call:
            result = translate_digest(digest, api_key="k", model=DEFAULT_MODEL, max_output_tokens=4096)
        self.assertEqual(call.call_count, 2)
        items = result["sections"][0]["items"]
        self.assertEqual(items[1]["summary"], "Revenue rose 1.5% to $11 billion.")
        self.assertNotIn("收入大增", json.dumps(result, ensure_ascii=False))
        self.assertTrue(items[0]["summary"].startswith("收入"))

    def test_many_failures_still_stop_the_translation(self):
        digest = self.digest(6)
        bad = {f"s0.i{n}.summary" for n in range(4)}  # 18 texts allow at most 3
        with patch("levyquant.editor._request_model", side_effect=self.responder(bad)):
            with self.assertRaises(EditorError) as caught:
                translate_digest(digest, api_key="k", model=DEFAULT_MODEL, max_output_tokens=4096)
        self.assertEqual(caught.exception.error_code, "translation_validation_failed")


class TranslationTests(unittest.TestCase):
    def setUp(self):
        self.key = "offline-translation-key"
        self.digest = {"language": "en", "title": "Lévy Quant Morning Briefing", "edition": "Morning Edition",
            "date": "2026-11-27", "cutoff": "2026-11-27T12:00:00Z", "mode": "live",
            "sections": [{"id": "quant_research", "title": "QUANT RESEARCH", "items": [{
                "title": "Method comparison", "summary": "Researchers use 120 observations.",
                "analysis": "Further testing remains necessary.", "source_ids": ["original-source-id"],
                "evidence": [{"source_id": "original-source-id", "quote": "Original English evidence."}],
                "event_time": None}]}], "coverage_warnings": ["Feed excerpts only."]}
        self.words = {"Method comparison": "方法比较", "Researchers use 120 observations.": "研究人员使用120个观测值。",
                      "Further testing remains necessary.": "仍需进一步测试。", "Feed excerpts only.": "仅使用来源摘要。"}
        # The literal checks below test strict rejection; the per-text English
        # fallback has its own tests in TranslationFallbackTests.
        strict = patch("levyquant.editor._keep_source_limit", return_value=0)
        strict.start()
        self.addCleanup(strict.stop)

    def object_for(self, payload):
        context = json.loads(payload["contents"][0]["parts"][0]["text"])
        return {"translations": {key: self.words[text] for key, text in context["texts"].items()}}

    def answer(self, payload, *args):
        return json.dumps(self.object_for(payload), ensure_ascii=False)

    def translate(self, digest=None):
        return translate_digest(self.digest if digest is None else digest, api_key=self.key,
                                model=DEFAULT_MODEL, max_output_tokens=4096)

    def test_structure_order_provenance_and_original_chinese_headline_are_preserved(self):
        second = deepcopy(self.digest["sections"][0]["items"][0])
        second["title"] = "已有中文标题 120"
        second["source_ids"] = ["another-source"]
        self.digest["sections"][0]["items"].append(second)
        self.digest["sections"].append({"id": "watchlist", "title": "WATCHLIST", "items": []})
        original = deepcopy(self.digest)
        with patch("levyquant.editor._request_model", side_effect=self.answer) as model:
            result = self.translate()
        self.assertEqual(model.call_count, 1)
        self.assertEqual(self.digest, original)
        self.assertEqual((result["language"], result["title"], result["edition"]), ("zh-CN", "Lévy Quant 晨间简报", "晨间版"))
        self.assertEqual([section["id"] for section in result["sections"]], ["quant_research", "watchlist"])
        self.assertEqual(result["sections"][1]["title"], SECTION_TITLES["zh-CN"][SECTION_IDS.index("watchlist")])
        self.assertEqual(result["sections"][1]["items"], [])
        for before, after in zip(original["sections"][0]["items"], result["sections"][0]["items"]):
            for field in ("source_ids", "evidence", "event_time"):
                self.assertEqual(after[field], before[field])
        self.assertEqual(result["sections"][0]["items"][1]["title"], second["title"])
        self.assertEqual(result["sections"][0]["items"][0]["summary"], "研究人员使用120个观测值。")
        self.assertEqual(result["coverage_warnings"], ["仅使用来源摘要。"])
        self.assertEqual((result["date"], result["cutoff"]), (original["date"], original["cutoff"]))
        request = model.call_args.args[0]
        keys = list(json.loads(request["contents"][0]["parts"][0]["text"])["texts"])
        schema = request["generationConfig"]["responseJsonSchema"]["properties"]["translations"]
        self.assertEqual((schema["required"], list(schema["properties"]), schema["additionalProperties"]), (keys, keys, False))
        sent = json.dumps(request, ensure_ascii=False)
        self.assertNotIn(second["title"], sent)
        self.assertNotIn("Original English evidence", sent)
        self.assertNotIn("original-source-id", sent)

    def test_missing_reordered_duplicate_or_extra_output_never_returns_a_partial_digest(self):
        for defect in ("missing", "reordered", "duplicate", "extra", "not_json"):
            with self.subTest(defect=defect):
                def invalid(payload, *args):
                    value = self.object_for(payload)
                    rows = value["translations"]
                    keys = list(rows)
                    if defect == "missing": rows.pop(keys[-1])
                    elif defect == "reordered":  # translations attached to the wrong keys
                        value["translations"] = dict(zip(keys, reversed(list(rows.values()))))
                    elif defect == "duplicate": rows["s9.i9.title"] = rows[keys[0]]
                    elif defect == "extra": value["url"] = "https://invented.example"
                    return "not JSON" if defect == "not_json" else json.dumps(value)
                with patch("levyquant.editor._request_model", side_effect=invalid) as model:
                    with self.assertRaises(EditorError) as caught:
                        self.translate()
                self.assertEqual(model.call_count, TRANSLATION_ATTEMPTS)
                self.assertEqual(caught.exception.error_code, "translation_validation_failed")

    def test_long_editions_translate_in_chunks_and_retry_only_the_bad_chunk(self):
        item = self.digest["sections"][0]["items"][0]
        items = []
        for number in range(TRANSLATION_CHUNK_SIZE):  # 3 fields each -> three chunks
            copy = deepcopy(item)
            copy["title"] = f"Method comparison {number}"
            self.words[copy["title"]] = f"方法比较 {number}"
            items.append(copy)
        self.digest["sections"][0]["items"] = items
        calls = []
        def flaky(payload, *args):
            context = json.loads(payload["contents"][0]["parts"][0]["text"])
            calls.append(list(context["texts"]))
            value = self.object_for(payload)
            if len(calls) == 2:
                value["translations"].pop(calls[-1][0])  # missing key
            return json.dumps(value, ensure_ascii=False)
        with patch("levyquant.editor._request_model", side_effect=flaky):
            result = self.translate()
        self.assertTrue(all(len(keys) <= TRANSLATION_CHUNK_SIZE for keys in calls))
        self.assertEqual(calls[1], calls[2])  # only the failed chunk was sent again
        targets = sum(len(keys) for keys in calls) - len(calls[1])
        self.assertEqual(targets, len(items) * 3 + 1)
        self.assertEqual([entry["title"] for entry in result["sections"][0]["items"]],
                         [f"方法比较 {number}" for number in range(len(items))])
        self.assertEqual(result["coverage_warnings"], ["仅使用来源摘要。"])

        def last_chunk_always_bad(payload, *args):
            value = self.object_for(payload)
            context = json.loads(payload["contents"][0]["parts"][0]["text"])
            if any(key.startswith("coverage.") for key in context["texts"]):
                value["translations"].pop(next(iter(value["translations"])))
            return json.dumps(value, ensure_ascii=False)
        original = deepcopy(self.digest)
        with patch("levyquant.editor._request_model", side_effect=last_chunk_always_bad):
            with self.assertRaises(EditorError) as caught:
                self.translate()
        self.assertEqual(caught.exception.error_code, "translation_validation_failed")
        self.assertEqual(self.digest, original)

    def test_headline_only_titles_with_figures_stay_in_their_original_wording(self):
        item = self.digest["sections"][0]["items"][0]
        title = "NVIDIA Options: On November 27th, 3.81 Million Contracts Were Traded"
        item.update(title=title, summary=HEADLINE_ONLY_SUMMARY, analysis="")
        self.words[HEADLINE_ONLY_SUMMARY] = "仅含标题；请打开原始来源了解详情。"
        with patch("levyquant.editor._request_model", side_effect=self.answer) as model:
            result = self.translate()
        self.assertEqual(result["sections"][0]["items"][0]["title"], title)
        self.assertNotIn(title, json.dumps(model.call_args.args[0]))
        item["title"] = "Example Company announces a research partnership"
        self.words[item["title"]] = "示例公司宣布研究合作"
        with patch("levyquant.editor._request_model", side_effect=self.answer):
            self.assertEqual(self.translate()["sections"][0]["items"][0]["title"], "示例公司宣布研究合作")

    def test_english_month_dates_match_chinese_dates_but_scale_changes_still_fail(self):
        source = "Microsoft Options: On November 27th, 296.13K Contracts Were Traded, With 3.53 Million Open Interest"
        title = self.digest["sections"][0]["items"][0]
        title["title"] = source
        for good in ("微软期权：11月27日成交296.13K张合约，未平仓合约3.53 million张",
                     "微软期权：November 27 成交296.13K张合约，未平仓合约3.53 million张"):
            self.words[source] = good
            with self.subTest(good=good), patch("levyquant.editor._request_model", side_effect=self.answer):
                self.assertEqual(self.translate()["sections"][0]["items"][0]["title"], good)
        for wrong in ("微软期权：11月27日成交296.13万张合约，未平仓合约353万张",
                      "微软期权：11月28日成交296.13K张合约，未平仓合约3.53 million张"):
            self.words[source] = wrong
            with self.subTest(wrong=wrong), patch("levyquant.editor._request_model", side_effect=self.answer):
                with self.assertRaises(EditorError):
                    self.translate()
        title["title"] = "Hong Kong gold imports surge in October; exports fell since May"
        self.words[title["title"]] = "香港10月黄金进口激增；出口自5月以来下降"
        with patch("levyquant.editor._request_model", side_effect=self.answer):
            self.assertEqual(self.translate()["sections"][0]["items"][0]["title"], self.words[title["title"]])
        self.words[title["title"]] = "香港11月黄金进口激增；出口自5月以来下降"
        with patch("levyquant.editor._request_model", side_effect=self.answer):
            with self.assertRaises(EditorError):
                self.translate()
        title["title"] = "Report due Nov. 27, 2026 as the board may 3 times review it"
        self.words[title["title"]] = "报告将于2026年11月27日提交，董事会可能审议3次"
        with patch("levyquant.editor._request_model", side_effect=self.answer):
            self.assertEqual(self.translate()["sections"][0]["items"][0]["title"], self.words[title["title"]])

    def test_numeric_sign_percent_currency_and_scale_are_literal_not_reinterpreted(self):
        source = "The rate is -2.5% and the total is $12 million."
        self.digest["sections"][0]["items"][0]["summary"] = source
        self.words[source] = "利率为 -2.5%，总额为 $12 million。"
        with patch("levyquant.editor._request_model", side_effect=self.answer):
            self.assertIn("$12 million", self.translate()["sections"][0]["items"][0]["summary"])
        for wrong in ("利率为 2.5%，总额为 $12 million。", "利率为 -2.5，总额为 $12 million。",
                      "利率为 -2.5%，总额为 $13 million。", "利率为 -2.5%，总额为 $12 billion。",
                      "利率为 -2.5%，总额为 12 million。", "利率为 -2.5%，总额为 $12 million，另有3项。"):
            with self.subTest(wrong=wrong):
                def altered(payload, *args):
                    value = self.object_for(payload)
                    summary = next(key for key in value["translations"] if key.endswith(".summary"))
                    value["translations"][summary] = wrong
                    return json.dumps(value)
                with patch("levyquant.editor._request_model", side_effect=altered) as model:
                    with self.assertRaises(EditorError): self.translate()
                self.assertEqual(model.call_count, TRANSLATION_ATTEMPTS)

    def test_dropped_thousands_separators_are_restored_but_other_number_changes_still_fail(self):
        source = "SAP is reportedly cutting at least 10,000 jobs; 1,250.5 points and 10000 units"
        self.digest["sections"][0]["items"][0]["summary"] = source
        for answer, expected in (
                ("据报道SAP将裁员至少10000人；1250.5点和10000个单位", "据报道SAP将裁员至少10,000人；1,250.5点和10000个单位"),
                ("据报道SAP将裁员至少10,000人；1,250.5点和10000个单位", "据报道SAP将裁员至少10,000人；1,250.5点和10000个单位")):
            self.words[source] = answer
            with self.subTest(answer=answer), patch("levyquant.editor._request_model", side_effect=self.answer):
                self.assertEqual(self.translate()["sections"][0]["items"][0]["summary"], expected)
        for wrong in ("据报道SAP将裁员至少1万人；1,250.5点和10000个单位",
                      "据报道SAP将裁员至少10001人；1,250.5点和10000个单位",
                      "据报道SAP将裁员至少10.000人；1,250.5点和10000个单位",
                      "据报道SAP将裁员至少100000人；1,250.5点和10000个单位"):
            self.words[source] = wrong
            with self.subTest(wrong=wrong), patch("levyquant.editor._request_model", side_effect=self.answer):
                with self.assertRaises(EditorError):
                    self.translate()

    def test_chinese_numeral_months_match_english_months_only(self):
        source = "The Nasdaq composite finished its best week since April, while the S&P 500 ended strong."
        self.digest["sections"][0]["items"][0]["summary"] = source
        for good in ("纳斯达克综合指数创下四月份以来最佳单周表现，标普500指数强势收盘。",
                     "纳斯达克综合指数创下4月以来最佳单周表现，标普500指数强势收盘。"):
            self.words[source] = good
            with self.subTest(good=good), patch("levyquant.editor._request_model", side_effect=self.answer):
                self.assertEqual(self.translate()["sections"][0]["items"][0]["summary"], good)
        for wrong in ("纳斯达克综合指数创下五月份以来最佳单周表现，标普500指数强势收盘。",
                      "纳斯达克综合指数创下十四月以来最佳单周表现，标普500指数强势收盘。"):
            self.words[source] = wrong
            with self.subTest(wrong=wrong), patch("levyquant.editor._request_model", side_effect=self.answer):
                with self.assertRaises(EditorError):
                    self.translate()

    def test_original_iso_timestamp_and_renderer_event_suffix_are_preserved(self):
        item = self.digest["sections"][0]["items"][0]
        item["event_time"] = {"value": "2026-11-27T14:00:00Z", "precision": "datetime", "status": "confirmed"}
        suffix = "\n2026-11-27 09:00 EST · datetime · confirmed"
        item["summary"] += suffix
        with patch("levyquant.editor._request_model", side_effect=self.answer) as model:
            result = self.translate()
        self.assertTrue(result["sections"][0]["items"][0]["summary"].endswith(suffix))
        self.assertNotIn("2026-11-27 09:00 EST", json.dumps(model.call_args.args[0]))
        source = "The record is timestamped 2026-11-27T14:00:00Z."
        item.update(summary=source, event_time=None)
        self.words[source] = "记录的时间戳是 2026-11-27T14:00:00Z。"
        with patch("levyquant.editor._request_model", side_effect=self.answer):
            self.assertIn("2026-11-27T14:00:00Z", self.translate()["sections"][0]["items"][0]["summary"])
        self.words[source] = "记录的时间戳是 2026-11-27 14:00:00Z。"
        with patch("levyquant.editor._request_model", side_effect=self.answer):
            with self.assertRaises(EditorError): self.translate()

    def test_new_links_html_or_unchanged_english_are_rejected_and_repair_uses_only_clean_input(self):
        for wrong in ("方法 https://invented.example/private", "方法 invented.example", "<b>方法</b>",
                      "&lt;script&gt;方法&lt;/script&gt;", "Method comparison"):
            with self.subTest(wrong=wrong):
                def invalid(payload, *args):
                    value = self.object_for(payload)
                    value["translations"][next(iter(value["translations"]))] = wrong
                    return json.dumps(value)
                with patch("levyquant.editor._request_model", side_effect=invalid) as model:
                    with self.assertRaises(EditorError): self.translate()
                self.assertEqual(model.call_count, TRANSLATION_ATTEMPTS)
        calls = []
        def repaired(payload, *args):
            calls.append(deepcopy(payload))
            value = self.object_for(payload)
            if len(calls) == 1:
                value["translations"][next(iter(value["translations"]))] = "错误 https://invented.example/private-marker"
            return json.dumps(value)
        with patch("levyquant.editor._request_model", side_effect=repaired):
            self.assertEqual(self.translate()["language"], "zh-CN")
        self.assertEqual(len(calls), 2)
        self.assertNotIn("private-marker", json.dumps(calls[1]))
        self.assertEqual(len(calls[1]["contents"]), 1)
        self.assertIn("correction", json.loads(calls[1]["contents"][0]["parts"][0]["text"]))

    def test_completely_empty_payload_skips_model_but_empty_edition_notices_are_translated(self):
        empty = {"language": "en", "sections": [{"id": "quant_research", "title": "QUANT RESEARCH", "items": []}], "coverage_warnings": []}
        with patch("levyquant.editor._request_model") as model:
            result = translate_digest(empty, api_key="", model=DEFAULT_MODEL, max_output_tokens=4096)
        model.assert_not_called()
        self.assertEqual(result["language"], "zh-CN")
        self.assertEqual(result["sections"][0]["title"], "量化研究")
        empty["coverage_warnings"] = ["Feed excerpts only."]
        with patch("levyquant.editor._request_model", side_effect=self.answer) as model:
            result = self.translate(empty)
        self.assertEqual(model.call_count, 1)
        self.assertEqual(result["coverage_warnings"], ["仅使用来源摘要。"])

    def test_real_request_wrapper_keeps_credentials_only_in_header_and_sends_no_metadata_or_links(self):
        self.digest.update(recipient="private-reader@example.org", smtp_password="private-password",
                           source_link="https://source.example/only-metadata")
        def respond(req, **kwargs):
            payload = json.loads(req.data)
            body = {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": self.answer(payload)}]}}]}
            return BytesIO(json.dumps(body).encode())
        with patch("levyquant.editor._OPEN", side_effect=respond) as opened:
            self.translate()
        self.assertEqual(opened.call_count, 1)
        req = opened.call_args.args[0]
        self.assertEqual(req.get_header("X-goog-api-key"), self.key)
        self.assertNotIn(self.key, req.full_url)
        for private in (self.key, "private-reader", "private-password", "source.example", "original-source-id", "Original English evidence"):
            self.assertNotIn(private, req.data.decode())
        payload = json.loads(req.data)
        self.assertEqual(payload["generationConfig"]["maxOutputTokens"], 4096)
        self.assertEqual(payload["generationConfig"]["responseMimeType"], "application/json")
        self.assertIn("quoted strings", payload["systemInstruction"]["parts"][0]["text"])
        self.assertNotIn("tools", payload)

    def test_invalid_input_or_transport_errors_stop_without_provider_body_leaks(self):
        invalid = deepcopy(self.digest)
        invalid["sections"][0]["items"][0]["summary"] = "https://not-public-copy.example/path"
        with patch("levyquant.editor._request_model") as model:
            with self.assertRaises(EditorError) as caught: self.translate(invalid)
        self.assertEqual(caught.exception.error_code, "translation_invalid_input")
        model.assert_not_called()
        with patch("levyquant.editor._OPEN", side_effect=URLError(self.key)) as opened:
            with self.assertRaises(EditorError) as caught: self.translate()
        self.assertEqual(opened.call_count, 1)
        self.assertEqual(caught.exception.error_code, "model_network_error")
        self.assertNotIn(self.key, str(caught.exception))


if __name__ == "__main__":
    unittest.main()
