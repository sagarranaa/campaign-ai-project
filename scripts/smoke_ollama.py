import asyncio
import sys

from app.schemas.generation import GenerationRequest
from app.services.content_validation import validate_variants
from app.services.ollama_provider import ollama_provider
from app.services.prompt_builder import build_generation_prompt


async def main() -> int:
    request = GenerationRequest(
        channel="sms",
        keyword="Summer Sale",
        count=5,
        tone="friendly and promotional",
        language="English",
        audience="existing customers",
        campaign_goal="Encourage customers to explore the summer collection",
        required_placeholders=["{customer_name}", "{offer_link}"],
    )
    model, variants = await ollama_provider.generate(request, build_generation_prompt(request))
    issues = validate_variants(variants, request.channel, request.required_placeholders, request.count)
    print(f"Model: {model}")
    print(f"Variant count: {len(variants)}")
    for index, variant in enumerate(variants, 1):
        print(f"{index}. ({variant.character_count} chars) {variant.content}")
    if issues:
        print("Validation issues:", [issue.__dict__ for issue in issues])
        return 1
    print("Validation: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
