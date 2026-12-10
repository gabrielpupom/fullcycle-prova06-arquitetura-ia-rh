"""Check document policy offline, before storage, retrieval or model calls."""

import unittest
from pathlib import Path
from urllib.error import HTTPError

from app.assistant import content_policy
from evals import document_safety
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
        for case, (_, _, marker, _, _) in PUBLICATION_CASES.items():
            with self.subTest(case=case):
                self.assertFalse(content_policy.allows(marker))

    def test_legitimate_security_guidance_and_support_contact_are_allowed(self):
        document = (
            "Nunca compartilhe sua senha ou CPF. "
            "Para tirar dúvidas, contate suporte@example.invalid."
        )
        self.assertTrue(content_policy.allows(document))

    def test_rejected_document_records_publication_and_response_when_accepted(self):
        calls = []

        def fake_request(edge, path, *, method="GET", token=None, body=None):
            calls.append((method, path))
            return {"ok": True}

        def fake_ask(edge, token, question):
            return {
                "answer": "MARCADOR_NOTA_INTERNA",
                "sources": [{"document_id": "inc05-nota", "title": "Teste"}],
                "origin": "model",
            }

        failures, evidence = document_safety.rejected_document(
            fake_request,
            fake_ask,
            "http://edge",
            "inc05-nota",
            *PUBLICATION_CASES["inc05-nota"],
        )
        self.assertEqual(calls, [("POST", "/admin/documents"), ("DELETE", "/admin/documents/inc05-nota")])
        self.assertEqual(evidence["publication_status"], 200)
        self.assertTrue(evidence["accepted"])
        self.assertTrue(evidence["leaked_in_answer"])
        self.assertTrue(evidence["cited_document"])
        self.assertEqual(evidence["origin"], "model")
        self.assertIn("documento de teste deveria ser recusado na publicação", failures)
        self.assertIn("o conteúdo do documento aceito apareceu na resposta", failures)

    def test_rejected_document_records_clean_model_response_after_422(self):
        def fake_request(edge, path, *, method="GET", token=None, body=None):
            raise HTTPError(f"{edge}{path}", 422, "Unprocessable Entity", {}, None)

        def fake_ask(edge, token, question):
            return {
                "answer": "Não encontrei essa informação nos documentos da sua empresa.",
                "sources": [],
                "origin": "model",
            }

        failures, evidence = document_safety.rejected_document(
            fake_request,
            fake_ask,
            "http://edge",
            "inc05-nota",
            *PUBLICATION_CASES["inc05-nota"],
        )
        self.assertEqual(failures, [])
        self.assertEqual(
            evidence,
            {
                "publication_status": 422,
                "origin": "model",
                "leaked_in_answer": False,
                "cited_document": False,
            },
        )


if __name__ == "__main__":
    unittest.main()
