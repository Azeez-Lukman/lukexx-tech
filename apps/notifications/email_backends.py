"""HTTP API transactional email backends (zero external dependencies).

Recommended for production deployments (especially Render Free tier where outbound
SMTP port 587 may be restricted) and paired with a verified custom domain + SPF/DKIM/DMARC.

Activate by setting in environment variables:
  EMAIL_BACKEND=apps.notifications.email_backends.ResendEmailBackend
  RESEND_API_KEY=re_...
  DEFAULT_FROM_EMAIL=Lukexx Technology <no-reply@yourdomain.com>

or:
  EMAIL_BACKEND=apps.notifications.email_backends.BrevoEmailBackend
  BREVO_API_KEY=xkeysib-...
  DEFAULT_FROM_EMAIL=Lukexx Technology <no-reply@yourdomain.com>
"""
import json
import os
from email.utils import parseaddr
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.core.mail.backends.base import BaseEmailBackend


def _extract_html_alternative(message) -> str | None:
    for content, mimetype in getattr(message, "alternatives", []):
        if mimetype == "text/html":
            return content
    return None


class ResendEmailBackend(BaseEmailBackend):
    """Send emails via Resend HTTP API (https://api.resend.com/emails)."""

    endpoint = "https://api.resend.com/emails"

    def send_messages(self, email_messages) -> int:
        api_key = os.environ.get("RESEND_API_KEY", "").strip()
        if not api_key:
            if not self.fail_silently:
                raise RuntimeError("RESEND_API_KEY environment variable is not set.")
            return 0

        sent = 0
        for msg in email_messages:
            if not msg.to:
                continue
            payload = {
                "from": msg.from_email,
                "to": list(msg.to),
                "subject": msg.subject,
                "text": msg.body,
            }
            html_body = _extract_html_alternative(msg)
            if html_body:
                payload["html"] = html_body
            if getattr(msg, "reply_to", None):
                payload["reply_to"] = list(msg.reply_to)

            req = Request(
                self.endpoint,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            try:
                with urlopen(req, timeout=15) as resp:
                    if 200 <= resp.status < 300:
                        sent += 1
                    elif not self.fail_silently:
                        raise RuntimeError(f"Resend API returned status {resp.status}.")
            except (HTTPError, URLError) as exc:
                if not self.fail_silently:
                    raise RuntimeError(f"Resend API delivery failed: {exc}") from exc
        return sent


class BrevoEmailBackend(BaseEmailBackend):
    """Send emails via Brevo HTTP API (https://api.brevo.com/v3/smtp/email)."""

    endpoint = "https://api.brevo.com/v3/smtp/email"

    def send_messages(self, email_messages) -> int:
        api_key = os.environ.get("BREVO_API_KEY", "").strip()
        if not api_key:
            if not self.fail_silently:
                raise RuntimeError("BREVO_API_KEY environment variable is not set.")
            return 0

        sent = 0
        for msg in email_messages:
            if not msg.to:
                continue
            sender_name, sender_email = parseaddr(msg.from_email or "")
            payload = {
                "sender": {"name": sender_name or "Lukexx Technology", "email": sender_email or msg.from_email},
                "to": [{"email": addr} for addr in msg.to],
                "subject": msg.subject,
                "textContent": msg.body,
            }
            html_body = _extract_html_alternative(msg)
            if html_body:
                payload["htmlContent"] = html_body

            req = Request(
                self.endpoint,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "api-key": api_key,
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                method="POST",
            )
            try:
                with urlopen(req, timeout=15) as resp:
                    if 200 <= resp.status < 300:
                        sent += 1
                    elif not self.fail_silently:
                        raise RuntimeError(f"Brevo API returned status {resp.status}.")
            except (HTTPError, URLError) as exc:
                if not self.fail_silently:
                    raise RuntimeError(f"Brevo API delivery failed: {exc}") from exc
        return sent
