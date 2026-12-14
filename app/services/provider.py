from typing import Protocol

from app.schemas.generation import GenerationRequest, GeneratedVariant


class GenerationProvider(Protocol):
    async def generate(
        self,
        request: GenerationRequest,
        prompt: str,
    ) -> tuple[str, list[GeneratedVariant]]:
        """Return the provider/model name and generated variants."""
        ...
