import asyncio
import json
import unittest

from fastapi import HTTPException
from unittest.mock import patch


from app.api.dependencies import require_verified_cpaas_identity
from app.schemas.generation import CampaignChannel, GeneratedVariant, GenerationRequest
from app.services.content_validation import validate_variants
from app.services.prompt_builder import build_generation_prompt
from app.services.ollama_provider import OllamaGenerationProvider, ProviderError


class GenerationCoreTests(unittest.TestCase):
    def test_prompt_contains_channel_and_placeholders(self):
        request = GenerationRequest(
            channel="whatsapp",
            keyword="Diwali",
            count=5,
            required_placeholders=["{{1}}", "#2#"],
        )
        prompt = build_generation_prompt(request)
        self.assertIn("CHANNEL: whatsapp", prompt)
        self.assertIn("{{1}}", prompt)
        self.assertIn("#2#", prompt)
        self.assertIn("Do not invent discounts", prompt)

    def test_valid_whatsapp_variants_pass(self):
        variants = [
            GeneratedVariant(
                id=str(i),
                content="Happy Diwali {{1}} {{2}}",
                character_count=len("Happy Diwali {{1}} {{2}}"),
            )
            for i in range(5)
        ]
        issues = validate_variants(
            variants,
            CampaignChannel.whatsapp,
            ["{{1}}", "{{2}}"],
            expected_count=5,
        )
        self.assertEqual(issues, [])

    def test_missing_placeholder_is_reported(self):
        variants = [
            GeneratedVariant(id=str(i), content="Happy Diwali {{1}}", character_count=20)
            for i in range(5)
        ]
        issues = validate_variants(
            variants,
            CampaignChannel.sms,
            ["{{1}}", "{{2}}"],
            expected_count=5,
        )
        self.assertTrue(any(issue.code == "missing_placeholder" for issue in issues))

    def test_email_requires_subject(self):
        variants = [
            GeneratedVariant(id=str(i), content="A campaign email body", character_count=21)
            for i in range(5)
        ]
        issues = validate_variants(
            variants,
            CampaignChannel.email,
            [],
            expected_count=5,
        )
        self.assertTrue(any(issue.code == "missing_subject" for issue in issues))

    def test_character_count_mismatch_is_reported(self):
        variants = [
            GeneratedVariant(id=str(i), content="Hello", character_count=99)
            for i in range(5)
        ]
        issues = validate_variants(
            variants,
            CampaignChannel.sms,
            [],
            expected_count=5,
        )
        self.assertTrue(any(issue.code == "character_count_mismatch" for issue in issues))

    def test_wrong_variant_count_is_reported(self):
        variants = [
            GeneratedVariant(id="one", content="Hello", character_count=5)
        ]
        issues = validate_variants(
            variants,
            CampaignChannel.sms,
            [],
            expected_count=5,
        )
        self.assertTrue(any(issue.code == "wrong_variant_count" for issue in issues))

    def test_ollama_provider_parses_structured_variants(self):
        request = GenerationRequest(channel="sms", keyword="Summer Sale", count=5)
        content = json.dumps({
            "variants": [
                {"content": f"Hello {{customer_{index}}}"} for index in range(5)
            ]
        })
        fake_response = json.dumps({"message": {"content": content}}).encode()

        class FakeHTTPResponse:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self):
                return fake_response

        provider = OllamaGenerationProvider("http://localhost:11434", "test-model")
        with patch("app.services.ollama_provider.urlopen", return_value=FakeHTTPResponse()):
            model, variants = provider._generate_sync(request, "test prompt")

        self.assertEqual(model, "test-model")
        self.assertEqual(len(variants), 5)
        self.assertEqual(variants[0].id, "variant-1")
        self.assertEqual(variants[0].character_count, len(variants[0].content))

    def test_ollama_provider_rejects_invalid_output(self):
        request = GenerationRequest(channel="sms", keyword="Summer Sale", count=5)
        fake_response = json.dumps({
            "message": {"content": "{not valid json"}
        }).encode()

        class FakeHTTPResponse:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self):
                return fake_response

        provider = OllamaGenerationProvider("http://localhost:11434", "test-model")
        with patch("app.services.ollama_provider.urlopen", return_value=FakeHTTPResponse()):
            with self.assertRaises(ProviderError):
                provider._generate_sync(request, "test prompt")

    def test_missing_authorization_is_rejected(self):
        with self.assertRaises(HTTPException) as raised:
            asyncio.run(require_verified_cpaas_identity(None))
        self.assertEqual(raised.exception.status_code, 401)

    def test_non_bearer_authorization_is_rejected(self):
        with self.assertRaises(HTTPException) as raised:
            asyncio.run(require_verified_cpaas_identity("Token abc123"))
        self.assertEqual(raised.exception.status_code, 401)

    def test_bearer_cpaas_token_is_required_and_accepted(self):
        self.assertIsNone(
            asyncio.run(require_verified_cpaas_identity("Bearer cpaas-test-token"))
        )


if __name__ == "__main__":
    unittest.main()
