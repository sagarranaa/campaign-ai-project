from enum import Enum

from pydantic import BaseModel, Field, field_validator


class CampaignChannel(str, Enum):
    sms = "sms"
    whatsapp = "whatsapp"
    rcs = "rcs"
    email = "email"


class GenerationRequest(BaseModel):
    channel: CampaignChannel
    keyword: str = Field(min_length=2, max_length=120)
    count: int = Field(default=5, ge=5, le=10)
    tone: str | None = Field(default=None, max_length=60)
    language: str = Field(default="English", min_length=2, max_length=40)
    audience: str | None = Field(default=None, max_length=160)
    campaign_goal: str | None = Field(default=None, max_length=160)
    required_placeholders: list[str] = Field(default_factory=list, max_length=30)
    additional_instructions: str | None = Field(default=None, max_length=1000)

    @field_validator("keyword")
    @classmethod
    def keyword_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("keyword cannot be blank")
        return value

    @field_validator("required_placeholders")
    @classmethod
    def placeholders_must_be_nonempty(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values]
        if any(not value for value in cleaned):
            raise ValueError("placeholders cannot be blank")
        return cleaned


class GeneratedVariant(BaseModel):
    id: str
    content: str
    subject: str | None = None
    character_count: int


class GenerationResponse(BaseModel):
    request_id: str
    channel: CampaignChannel
    variants: list[GeneratedVariant]
    model: str
    message: str
