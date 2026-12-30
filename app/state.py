"""What the graph remembers during one call. Plain values only, so it can be saved after every step."""

import operator
from typing import Annotated, TypedDict


class CallState(TypedDict, total=False):
    # Fixed for the call
    call_id: str
    visit_id: int
    visit_date: str
    name: str
    appliance: str
    current_slot: int

    # The latest customer event and what it means
    event: dict            # {"id", "kind", "value"}
    reading: dict          # CustomerReply as a dict
    flags: list[str]       # "urgent" and/or "opt_out"

    # Progress
    language: str
    stage: str             # "menu" or "details"
    intent: str | None     # confirm, reschedule, check_cancel or not_home
    details: dict          # appliance_problem, address_landmark, preferred_time, slot_id
    ready: bool            # the detail agent has nothing left to ask
    offered: list[int]     # slots the agent has just offered
    turns: int
    no_answers: int
    mistakes: int
    asks: int
    time_misses: int

    # Results
    outcome: str | None    # confirmed, rescheduled, cancelled or needs_human
    reason: str
    say: list[str]         # what the agent will say next
    transcript: Annotated[list[dict], operator.add]
