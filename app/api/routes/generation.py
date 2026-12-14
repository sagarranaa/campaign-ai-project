import logging
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import require_verified_cpaas_identity
from app.schemas.generation import GenerationRequest, GenerationResponse
from app.services.content_validation import validate_variants
from app.services.ollama_provider import ProviderError, ollama_provider
from app.services.prompt_builder import build_generation_prompt

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1",
    tags=["generation"],
    dependencies=[Depends(require_verified_cpaas_identity)],
)


@router.post(
    "/generations",
    response_model=GenerationResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate campaign message variants",
)
async def generate_campaign_content(payload: GenerationRequest) -> GenerationResponse:
    """Generate and validate campaign copy after CPaaS identity authorization."""
    prompt = build_generation_prompt(payload)
    try:
        model_name, variants = await ollama_provider.generate(payload, prompt)
    except ProviderError as exc:
        logger.warning("Campaign generation provider failure: %s", exc)
        user_message = (
            "The AI model is taking longer than expected. Please try again with 5 suggestions."
            if "too long to respond" in str(exc).lower()
            else "We could not generate suggestions right now. Please try again in a moment."
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=user_message,
        ) from exc

    issues = validate_variants(
        variants,
        payload.channel,
        payload.required_placeholders,
        expected_count=payload.count,
    )
    if issues:
        # Do not return malformed, over-limit, or placeholder-dropping copy to the UI.
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={
                "message": "The AI response did not pass campaign content validation.",
                "issues": [issue.__dict__ for issue in issues],
            },
        )

    return GenerationResponse(
        request_id=str(uuid4()),
        channel=payload.channel,
        variants=variants,
        model=model_name,
        message="Campaign suggestions generated successfully. Review before using.",
    )
