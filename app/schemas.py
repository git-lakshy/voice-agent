"""The JSON shapes the model must return. Anything else is rejected."""

from typing import Literal

from pydantic import BaseModel, Field

Intent = Literal[
    "confirm", "cancel", "reschedule", "not_home", "give_details",
    "yes", "no", "question", "urgent", "opt_out", "unclear",
]


class CustomerReply(BaseModel):
    """What one customer reply says. Use null for anything the customer did not say."""

    intent: Intent = Field(description="The main thing the customer wants")
    appliance_problem: str | None = Field(description="The fault, as a short English phrase")
    address_landmark: str | None = Field(description="A place near the home, as the customer said it")
    preferred_time: str | None = Field(
        description="The customer's exact words about time, copied and not translated"
    )
    question: str | None = Field(description="A question the customer asked, in their words")
    language: Literal["en", "hi", "hinglish"] = Field(
        description="hi = Hindi in Devanagari, hinglish = Hindi in Latin letters"
    )


class FaqAnswer(BaseModel):
    """An answer taken only from the given passages."""

    answerable: bool = Field(description="True only if a passage states the answer")
    answer: str | None = Field(description="One or two short sentences, or null")
    source: str | None = Field(description="The id of the passage used, or null")
