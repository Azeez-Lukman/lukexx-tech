"""Phase 4 backend service & security invariant tests."""
from types import SimpleNamespace
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from apps.audit.services import _scrub_metadata
from apps.documents.services import validate_uploaded_file


class BackendSecurityInvariantTests(SimpleTestCase):
    def test_audit_metadata_scrubs_sensitive_keys(self):
        dirty = {
            "action_note": "ok",
            "password": "secret-value",
            "client_nin": "12345678901",
            "nested": {"api_token": "tok-abc", "safe": "yes"},
        }
        clean = _scrub_metadata(dirty)
        self.assertEqual(clean["action_note"], "ok")
        self.assertEqual(clean["password"], "[REDACTED]")
        self.assertEqual(clean["client_nin"], "[REDACTED]")
        self.assertEqual(clean["nested"]["api_token"], "[REDACTED]")
        self.assertEqual(clean["nested"]["safe"], "yes")

    def test_document_upload_rejects_disallowed_extension(self):
        bad_file = SimpleNamespace(name="script.exe", size=1024)
        with self.assertRaises(ValidationError):
            validate_uploaded_file(bad_file)

    def test_document_upload_accepts_pdf(self):
        good_file = SimpleNamespace(name="certificate.pdf", size=1024)
        validate_uploaded_file(good_file)

    def test_document_upload_rejects_oversized_file(self):
        huge_file = SimpleNamespace(name="scan.pdf", size=25 * 1024 * 1024)
        with self.assertRaises(ValidationError):
            validate_uploaded_file(huge_file)
