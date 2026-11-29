from datetime import datetime, timezone
import base64
import json
import unittest
from urllib.error import HTTPError, URLError

from levyquant import ses_api
from levyquant.smtp_delivery import DeliveryError, DeliveryUncertain, prepare_message

ENV = {"SES_API_ACCESS_KEY_ID": "AKIA" + "B" * 16, "SES_API_SECRET_ACCESS_KEY": "x" * 40,
       "SES_API_REGION": "us-east-1", "MAIL_FROM_ADDRESS": "daily@levyquant.ai"}


class FakeResponse:
    def __init__(self, status, body):
        self.status, self.body = status, body

    def read(self, limit):
        return self.body[:limit]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeOpener:
    def __init__(self, result):
        self.result, self.requests = result, []

    def open(self, request, timeout):
        self.requests.append(request)
        if isinstance(self.result, BaseException):
            raise self.result
        return self.result


def message():
    return prepare_message("Code", "<p>123456</p>", "123456", "daily@levyquant.ai", "owner@example.org", "admin-login-x")


class SettingsTests(unittest.TestCase):
    def test_settings_require_every_value_and_a_levyquant_sender(self):
        self.assertEqual(ses_api.settings_from_env(ENV)["sender"], "daily@levyquant.ai")
        for name in ses_api.ENVIRONMENT_NAMES:
            self.assertIsNone(ses_api.settings_from_env({**ENV, name: ""}))
        for name, value in (("MAIL_FROM_ADDRESS", "daily@gmail.com"), ("SES_API_REGION", "us-east-1/../x"),
                            ("SES_API_ACCESS_KEY_ID", "not-a-key"), ("SES_API_ACCESS_KEY_ID", "ASIA" + "B" * 16),
                            ("SES_API_SECRET_ACCESS_KEY", "short")):
            self.assertIsNone(ses_api.settings_from_env({**ENV, name: value}))

    def test_signed_request_targets_ses_v2_and_never_contains_the_secret(self):
        settings = ses_api.settings_from_env(ENV)
        request = ses_api.signed_request(settings, b"{}", datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc))
        self.assertEqual(request.full_url, "https://email.us-east-1.amazonaws.com/v2/email/outbound-emails")
        authorization = request.get_header("Authorization")
        self.assertTrue(authorization.startswith(
            "AWS4-HMAC-SHA256 Credential=AKIA" + "B" * 16 + "/20261129/us-east-1/ses/aws4_request, "
            "SignedHeaders=content-type;host;x-amz-date, Signature="))
        self.assertEqual(request.get_header("X-amz-date"), "20261129T120000Z")
        self.assertNotIn("x" * 40, json.dumps(dict(request.header_items())))
        again = ses_api.signed_request(settings, b"{}", datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc))
        self.assertEqual(again.get_header("Authorization"), authorization)


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.settings = ses_api.settings_from_env(ENV)

    def send(self, result):
        opener = FakeOpener(result)
        outcome = ses_api.transport(self.settings, opener=opener)(message(), username="daily@levyquant.ai")
        return outcome, opener

    def test_accepted_only_with_200_and_message_id(self):
        outcome, opener = self.send(FakeResponse(200, b'{"MessageId":"abc"}'))
        self.assertEqual(outcome["status"], "accepted")
        body = json.loads(opener.requests[0].data)
        self.assertEqual(body["Destination"], {"ToAddresses": ["owner@example.org"]})
        self.assertIn(b"123456", base64.b64decode(body["Content"]["Raw"]["Data"]))
        with self.assertRaises(DeliveryUncertain):
            self.send(FakeResponse(200, b"{}"))

    def test_http_errors_are_definite_rejections(self):
        for code, stage in ((403, "auth"), (400, "data"), (500, "data")):
            with self.subTest(code=code), self.assertRaises(DeliveryError) as caught:
                self.send(HTTPError("https://example", code, "x", {}, None))
            self.assertNotIsInstance(caught.exception, DeliveryUncertain)
            self.assertEqual((caught.exception.stage, caught.exception.smtp_code), (stage, code))

    def test_rejection_keeps_only_the_aws_error_type_name(self):
        from email.message import Message
        from io import BytesIO
        headers = Message()
        headers["x-amzn-ErrorType"] = "SignatureDoesNotMatch:http://internal.amazon.com/"
        with self.assertRaises(DeliveryError) as caught:
            self.send(HTTPError("https://example", 403, "x", headers,
                                BytesIO(b'{"message":"arn:aws:iam::123:user/x is not authorized owner@example.org"}')))
        self.assertEqual(caught.exception.provider_code, "SignatureDoesNotMatch")
        with self.assertRaises(DeliveryError) as caught:
            self.send(HTTPError("https://example", 403, "x", Message(),
                                BytesIO(b'{"__type":"com.amazon#AccessDeniedException","message":"secret text"}')))
        self.assertEqual(caught.exception.provider_code, "AccessDeniedException")
        with self.assertRaises(DeliveryError) as caught:
            self.send(HTTPError("https://example", 403, "x", Message(), BytesIO(b"<html>owner@example.org</html>")))
        self.assertIsNone(caught.exception.provider_code)

        class Odd:
            headers = {"x-amzn-ErrorType": 123}
            def read(self, limit):
                return b"[1]"
        self.assertIsNone(ses_api.provider_error_type(Odd()))
        self.assertIsNone(ses_api.provider_error_type(HTTPError("https://example", 403, "x", None, None)))

    def test_unreachable_is_rejected_but_timeouts_are_uncertain(self):
        with self.assertRaises(DeliveryError) as caught:
            self.send(URLError(ConnectionRefusedError()))
        self.assertNotIsInstance(caught.exception, DeliveryUncertain)
        for error in (URLError(TimeoutError()), TimeoutError()):
            with self.subTest(error=error), self.assertRaises(DeliveryUncertain):
                self.send(error)

    def test_rejects_other_senders_or_multiple_recipients(self):
        with self.assertRaises(DeliveryError):
            ses_api.transport(self.settings, opener=FakeOpener(None))(message(), username="other@levyquant.ai")


if __name__ == "__main__":
    unittest.main()
