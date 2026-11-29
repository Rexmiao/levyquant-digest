"""Amazon SES v2 HTTPS sending for administrator sign-in codes.

Hugging Face Spaces block outbound SMTP, so the Space sends each code with one
signed HTTPS request (SigV4, standard library only) instead of waiting for the
GitHub Actions mail worker. The transport has the same contract as
``smtp_delivery`` transports: it returns ``{"status": "accepted"}``, raises
``DeliveryError`` when SES has certainly not accepted the message, and raises
``DeliveryUncertain`` when the request may have reached SES. It never logs or
returns private data, keys or provider messages.
"""
from __future__ import annotations

import base64
from datetime import datetime, timezone
import hashlib
import hmac
import json
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener, HTTPRedirectHandler

from .smtp_delivery import DeliveryError, DeliveryUncertain

ENVIRONMENT_NAMES = ("SES_API_ACCESS_KEY_ID", "SES_API_SECRET_ACCESS_KEY", "SES_API_REGION", "MAIL_FROM_ADDRESS")
TIMEOUT_SECONDS = 15
_REGION = re.compile(r"[a-z]{2}(?:-[a-z]+)+-[0-9]\Z")
# Long-term IAM user keys only: temporary ASIA... keys need a session token this
# transport does not sign, so they would always be rejected with HTTP 403.
_ACCESS_KEY = re.compile(r"AKIA[A-Z0-9]{12,124}\Z")
_SECRET = re.compile(r"[A-Za-z0-9/+=]{30,128}\Z")
_SENDER = re.compile(r"[a-z0-9._%+-]+@(?:[a-z0-9-]+\.)*levyquant\.ai\Z")
# Credential, signature and permission failures: direct sending is misconfigured.
CONFIGURATION_STATUSES = frozenset({400, 401, 403, 404})


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def settings_from_env(environment) -> dict | None:
    """Return validated direct-send settings, or None when any value is absent or invalid."""
    values = {name: environment.get(name, "") for name in ENVIRONMENT_NAMES}
    if not all(isinstance(value, str) and value.strip() for value in values.values()):
        return None
    values = {name: value.strip() for name, value in values.items()}  # tolerate pasted whitespace
    sender = values["MAIL_FROM_ADDRESS"].strip().lower()
    if (not _ACCESS_KEY.fullmatch(values["SES_API_ACCESS_KEY_ID"])
            or not _SECRET.fullmatch(values["SES_API_SECRET_ACCESS_KEY"])
            or not _REGION.fullmatch(values["SES_API_REGION"])
            or not _SENDER.fullmatch(sender)):
        return None
    return {"access_key": values["SES_API_ACCESS_KEY_ID"], "secret_key": values["SES_API_SECRET_ACCESS_KEY"],
            "region": values["SES_API_REGION"], "sender": sender}


def _sign(key: bytes, text: str) -> bytes:
    return hmac.new(key, text.encode("utf-8"), hashlib.sha256).digest()


def signed_request(settings: dict, body: bytes, now: datetime | None = None) -> Request:
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    amz_date, day = now.strftime("%Y%m%dT%H%M%SZ"), now.strftime("%Y%m%d")
    host = f"email.{settings['region']}.amazonaws.com"
    path = "/v2/email/outbound-emails"
    canonical = "\n".join(["POST", path, "", "content-type:application/json", "host:" + host,
                           "x-amz-date:" + amz_date, "", "content-type;host;x-amz-date",
                           hashlib.sha256(body).hexdigest()])
    scope = f"{day}/{settings['region']}/ses/aws4_request"
    to_sign = "\n".join(["AWS4-HMAC-SHA256", amz_date, scope, hashlib.sha256(canonical.encode("utf-8")).hexdigest()])
    key = _sign(_sign(_sign(_sign(("AWS4" + settings["secret_key"]).encode("utf-8"), day),
                            settings["region"]), "ses"), "aws4_request")
    signature = hmac.new(key, to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
    authorization = (f"AWS4-HMAC-SHA256 Credential={settings['access_key']}/{scope}, "
                     f"SignedHeaders=content-type;host;x-amz-date, Signature={signature}")
    return Request(f"https://{host}{path}", data=body, method="POST", headers={
        "Content-Type": "application/json", "X-Amz-Date": amz_date, "Authorization": authorization,
        "User-Agent": "LevyQuant-Space"})


def provider_error_type(error) -> str | None:
    """AWS's error-type name from an HTTP error (header or JSON __type), letters only, or None."""
    candidates = []
    try:
        candidates.append((error.headers or {}).get("x-amzn-ErrorType") or "")
    except Exception:
        pass
    try:
        body = json.loads(error.read(4096) or b"{}")
        if isinstance(body, dict):
            candidates.append(str(body.get("__type") or body.get("code") or ""))
    except Exception:
        pass
    for value in candidates:
        try:
            name = str(value).split(":", 1)[0].rsplit("#", 1)[-1]
        except Exception:
            continue
        if re.fullmatch(r"[A-Za-z]{3,64}", name):
            return name
    return None


def transport(settings: dict, *, opener=None):
    """Build a transport(message, username=..., password=...) for subscription_mail._send_admin_codes."""
    open_url = (opener or build_opener(_NoRedirect())).open

    def send(message, *, username=None, password=None):
        recipients = message.get_all("To") or []
        if len(recipients) != 1 or username != settings["sender"]:
            raise DeliveryError("Direct SES message is not a single-recipient message from the sender.",
                                stage="validation")
        raw = message.as_bytes()
        body = json.dumps({"FromEmailAddress": settings["sender"],
                           "Destination": {"ToAddresses": [str(recipients[0])]},
                           "Content": {"Raw": {"Data": base64.b64encode(raw).decode("ascii")}}},
                          separators=(",", ":")).encode("utf-8")
        request = signed_request(settings, body)
        try:
            with open_url(request, timeout=TIMEOUT_SECONDS) as response:
                status = response.status
                content = response.read(65536)
        except HTTPError as error:
            # SES answered with an error, so it did not accept this message. Keep
            # only AWS's error-type name (e.g. SignatureDoesNotMatch), never its text.
            rejection = DeliveryError("SES rejected the request.", stage="auth" if error.code in (401, 403) else "data",
                                      smtp_code=error.code if 100 <= error.code <= 599 else None)
            rejection.provider_code = provider_error_type(error)
            raise rejection from None
        except (URLError, ConnectionRefusedError) as error:
            reason = getattr(error, "reason", error)
            if isinstance(reason, (ConnectionRefusedError, OSError)) and not isinstance(reason, TimeoutError):
                raise DeliveryError("SES endpoint was unreachable.", stage="connect") from None
            raise DeliveryUncertain("SES request outcome is unknown.", stage="data") from None
        except (TimeoutError, OSError):
            raise DeliveryUncertain("SES request outcome is unknown.", stage="data") from None
        try:
            accepted = status == 200 and isinstance(json.loads(content).get("MessageId"), str)
        except (ValueError, AttributeError):
            accepted = False
        if not accepted:
            raise DeliveryUncertain("SES response was not a clear acceptance.", stage="data", smtp_code=status)
        return {"status": "accepted", "smtp_code": 250}

    return send
