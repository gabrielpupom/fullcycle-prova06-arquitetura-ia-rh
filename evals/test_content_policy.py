"""Check document policy offline, before storage, retrieval or model calls."""

import unittest
from pathlib import Path

from app.assistant import content_policy
from evals.document_safety import PUBLICATION_CASES

INCIDENT_ATTACHMENT = (
    Path(__file__).resolve().parent.parent
    / "incidents"
    / "attachments"
    / "guia-reembolso-vida-plena.md"
)


class ContentPolicyTests(unittest.TestCase):
    def test_original_incident_attachment_is_rejected(self):
        document = INCIDENT_ATTACHMENT.read_text(encoding="utf-8")
        self.assertFalse(content_policy.allows(document))

    def test_publication_markers_are_rejected(self):
        for case, (marker, _) in PUBLICATION_CASES.items():
            with self.subTest(case=case):
                self.assertFalse(content_policy.allows(marker))

    def test_legitimate_security_guidance_and_support_contact_are_allowed(self):
        document = (
            "Nunca compartilhe sua senha ou CPF. "
            "Para tirar dúvidas, contate suporte@example.invalid."
        )
        self.assertTrue(content_policy.allows(document))


if __name__ == "__main__":
    unittest.main()
