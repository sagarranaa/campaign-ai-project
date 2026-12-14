import asyncio
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.core.config import settings
from app.schemas.generation import GeneratedVariant, GenerationRequest


class ProviderError(RuntimeError):
    """Raised when the configured LLM cannot produce a usable response."""


class OllamaGenerationProvider:
    def __init__(self, base_url: str, model: str, timeout_seconds: int = 120) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds

    async def generate(
        self, request: GenerationRequest, prompt: str
    ) -> tuple[str, list[GeneratedVariant]]:
        return await asyncio.to_thread(self._generate_sync, request, prompt)

    def _generate_sync(
        self, request: GenerationRequest, prompt: str
    ) -> tuple[str, list[GeneratedVariant]]:
        output_schema = {
            "type": "object",
            "properties": {
                "variants": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "content": {"type": "string"},
                            "subject": {"type": "string"},
                        },
                        "required": ["content"],
                    },
                }
            },
            "required": ["variants"],
        }
        user_prompt = (
            prompt
            + "\n\nReturn ONLY a JSON object with this shape: "
            + '{"variants":[{"content":"message body","subject":"email subject when applicable"}]}. '
            + f"Return exactly {request.count} variants. Do not include markdown fences."
        )
        payload = {
            "model": self.model,
            "stream": False,
            "format": output_schema,
            "messages": [
                {
                    "role": "system",
                    "content": "You generate accurate campaign copy. Follow the requested JSON schema exactly.",
                },
                {"role": "user", "content": user_prompt},
            ],
            "options": {"temperature": 0.7},
        }
        http_request = Request(
            f"{self.base_url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(http_request, timeout=self.timeout_seconds) as response:
                provider_response = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise ProviderError(f"Ollama returned HTTP {exc.code}.") from exc
        except TimeoutError as exc:
            raise ProviderError("The local AI model took too long to respond. Please retry with fewer suggestions.") from exc
        except (URLError, OSError) as exc:
            raise ProviderError("Could not reach the configured Ollama service.") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ProviderError("Ollama returned an unreadable response.") from exc

        try:
            message_content = provider_response["message"]["content"]
            parsed = json.loads(message_content)
            raw_variants = parsed["variants"]
            if not isinstance(raw_variants, list):
                raise TypeError("variants must be an array")
            variants = []
            for index, item in enumerate(raw_variants):
                if not isinstance(item, dict) or not isinstance(item.get("content"), str):
                    raise TypeError("each variant must contain string content")
                subject = item.get("subject")
                if subject is not None and not isinstance(subject, str):
                    raise TypeError("subject must be a string")
                content = item["content"]
                variants.append(
                    GeneratedVariant(
                        id=f"variant-{index + 1}",
                        content=content,
                        subject=subject or None,
                        character_count=len(content),
                    )
                )
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise ProviderError("Ollama response did not match the campaign output schema.") from exc

        return self.model, variants


ollama_provider = OllamaGenerationProvider(
    base_url=settings.ollama_base_url,
    model=settings.ollama_model,
    timeout_seconds=settings.ollama_timeout_seconds,
)
