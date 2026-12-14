from dataclasses import dataclass

from app.core.channel_rules import CHANNEL_RULES
from app.schemas.generation import CampaignChannel, GeneratedVariant


@dataclass(frozen=True)
class ContentIssue:
    variant_id: str
    field: str
    code: str
    message: str


def validate_variant(
    variant: GeneratedVariant,
    channel: CampaignChannel,
    required_placeholders: list[str],
) -> list[ContentIssue]:
    rules = CHANNEL_RULES[channel]
    issues: list[ContentIssue] = []

    body = variant.content or ""
    if not body.strip():
        issues.append(ContentIssue(variant.id, "content", "empty_body", "Message body is empty."))

    if variant.character_count != len(body):
        issues.append(
            ContentIssue(
                variant.id,
                "character_count",
                "character_count_mismatch",
                "Reported character count does not match the message body length.",
            )
        )

    if len(body) > rules.max_body_characters:
        issues.append(
            ContentIssue(
                variant.id,
                "content",
                "body_too_long",
                f"Message body exceeds the {rules.max_body_characters}-character channel limit.",
            )
        )

    for placeholder in required_placeholders:
        if placeholder not in body:
            issues.append(
                ContentIssue(
                    variant.id,
                    "content",
                    "missing_placeholder",
                    f"Required placeholder is missing: {placeholder}",
                )
            )

    if channel == CampaignChannel.email:
        subject = (variant.subject or "").strip()
        if not subject:
            issues.append(ContentIssue(variant.id, "subject", "missing_subject", "Email subject is required."))
        elif len(subject) > (rules.max_subject_characters or 0):
            issues.append(
                ContentIssue(
                    variant.id,
                    "subject",
                    "subject_too_long",
                    f"Email subject exceeds the {rules.max_subject_characters}-character limit.",
                )
            )
    elif variant.subject:
        issues.append(
            ContentIssue(
                variant.id,
                "subject",
                "unexpected_subject",
                "Only email variants may contain a subject.",
            )
        )

    return issues


def validate_variants(
    variants: list[GeneratedVariant],
    channel: CampaignChannel,
    required_placeholders: list[str],
    expected_count: int,
) -> list[ContentIssue]:
    issues: list[ContentIssue] = []

    if len(variants) != expected_count:
        issues.append(
            ContentIssue(
                variant_id="",
                field="variants",
                code="wrong_variant_count",
                message=f"Expected {expected_count} variants, received {len(variants)}.",
            )
        )

    seen_ids: set[str] = set()
    for variant in variants:
        if variant.id in seen_ids:
            issues.append(
                ContentIssue(variant.id, "id", "duplicate_variant_id", "Variant IDs must be unique.")
            )
        seen_ids.add(variant.id)
        issues.extend(validate_variant(variant, channel, required_placeholders))

    return issues
