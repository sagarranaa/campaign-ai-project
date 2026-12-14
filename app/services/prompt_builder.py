from app.core.channel_rules import CHANNEL_RULES
from app.schemas.generation import GenerationRequest


def build_generation_prompt(request: GenerationRequest) -> str:
    rules = CHANNEL_RULES[request.channel]
    placeholders = request.required_placeholders or []

    sections = [
        "ROLE: You write accurate, useful campaign messages for a business.",
        "TASK: Create the requested number of distinct campaign message variants.",
        f"CHANNEL: {request.channel.value}",
        f"CAMPAIGN KEYWORD: {request.keyword}",
        f"NUMBER OF VARIANTS: {request.count}",
        f"LANGUAGE: {request.language}",
        f"CHANNEL GUIDANCE: {rules.instructions}",
        f"BODY CHARACTER LIMIT: {rules.max_body_characters}",
        "ACCURACY: Do not invent discounts, prices, dates, URLs, product claims, guarantees, or business facts that were not supplied.",
        "PLACEHOLDERS: Preserve every supplied placeholder exactly as written. Do not translate, rename, reorder internally, or remove placeholders.",
        "OUTPUT: Return structured data matching the API response schema. Do not add commentary outside the structured output.",
    ]

    if rules.max_subject_characters is not None:
        sections.append(f"EMAIL SUBJECT CHARACTER LIMIT: {rules.max_subject_characters}")
    if request.tone:
        sections.append(f"TONE: {request.tone}")
    if request.audience:
        sections.append(f"TARGET AUDIENCE: {request.audience}")
    if request.campaign_goal:
        sections.append(f"CAMPAIGN GOAL: {request.campaign_goal}")
    if placeholders:
        sections.append("REQUIRED PLACEHOLDERS (copy exactly): " + ", ".join(placeholders))
    if request.additional_instructions:
        sections.append("ADDITIONAL USER INSTRUCTIONS: " + request.additional_instructions)

    sections.append(
        "If essential business details are missing, write neutral copy rather than making up facts. "
        "Make variants meaningfully different in opening, phrasing, or call to action."
    )
    return "\n".join(sections)
