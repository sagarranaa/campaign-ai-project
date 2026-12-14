from dataclasses import dataclass

from app.schemas.generation import CampaignChannel


@dataclass(frozen=True)
class ChannelRules:
    max_body_characters: int
    max_subject_characters: int | None
    instructions: str


CHANNEL_RULES: dict[CampaignChannel, ChannelRules] = {
    CampaignChannel.sms: ChannelRules(
        max_body_characters=1024,
        max_subject_characters=None,
        instructions="Write concise plain-text SMS copy. Keep the call to action clear. Avoid markdown and unnecessary line breaks.",
    ),
    CampaignChannel.whatsapp: ChannelRules(
        max_body_characters=1024,
        max_subject_characters=None,
        instructions="Write conversational WhatsApp copy. Use restrained WhatsApp formatting only when useful. Keep the message easy to scan.",
    ),
    CampaignChannel.rcs: ChannelRules(
        max_body_characters=2500,
        max_subject_characters=None,
        instructions="Write RCS message text suitable for a rich messaging experience. Keep the main message clear and do not invent card assets or buttons.",
    ),
    CampaignChannel.email: ChannelRules(
        max_body_characters=10000,
        max_subject_characters=150,
        instructions="Write an email subject and a well-structured email body. Return the subject separately from the body. Do not include HTML unless explicitly requested.",
    ),
}
