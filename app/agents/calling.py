"""Agent 1: greets the customer, offers 1, 2 or 3 and handles each choice."""

from app import config
from app.messages import say
from app.slots import label
from app.state import CallState


def greeting(state: CallState) -> str:
    language = state["language"]
    return say("greeting", language, name=state["name"], appliance=state["appliance"],
               time=label(state["current_slot"], language))


def hand_over(reason: str) -> dict:
    return {"outcome": "needs_human", "reason": reason}


def calling_agent(state: CallState) -> dict:
    if not state.get("event"):  # the call has just started
        return {"say": [greeting(state)]}

    language, spoken = state["language"], state.get("say", [])
    reading, wanted = state["reading"], state.get("intent")
    intent = reading["intent"]

    def reply(*keys: str, **changes) -> dict:
        return {"say": spoken + [say(key, language) for key in keys], **changes}

    # Silence. What it means depends on how far the call got.
    if intent in ("no_answer", "hang_up"):
        if wanted in ("confirm", "reschedule", "not_home", "check_cancel"):
            if wanted == "confirm":  # still "confirm" only if they never asked for another time
                return {"outcome": "confirmed", "reason": "Pressed 1, then the call ended before all details were given"}
            return hand_over(f"The call ended before the customer finished ({wanted.replace('_', ' ')})")
        tries = state["no_answers"] + 1
        if tries >= config.MAX_NO_ANSWER:
            return {**hand_over(f"No answer after {tries} calls, so the visit is unconfirmed"), "no_answers": tries}
        return {"no_answers": tries, "say": [greeting(state)]}  # call again

    if intent == "cancel":
        # A key press is certain. Speech is checked first, because a cancelled slot goes to someone else.
        if state["event"]["kind"] == "key" or wanted == "check_cancel":
            return {"outcome": "cancelled", "reason": "The customer cancelled, so the slot is free for someone waiting"}
        return reply("check_cancel", intent="check_cancel", stage="menu")
    if intent == "yes" and wanted == "check_cancel":
        return {"outcome": "cancelled", "reason": "The customer cancelled, so the slot is free for someone waiting"}
    if intent == "no" and wanted == "check_cancel":
        return reply("menu", intent=None)

    if intent == "not_home":
        return reply("not_home", intent="not_home", stage="menu", offered=[])
    if intent in ("confirm", "yes") and wanted != "not_home":
        return reply("confirm_ack", intent="confirm", stage="details")
    if intent == "confirm" and state["event"]["kind"] == "key":  # changed their mind about not being home
        return reply("confirm_ack", intent="confirm", stage="details")
    if intent == "reschedule" or (intent in ("give_details", "unclear") and reading["preferred_time"]):
        return reply("reschedule_ack", intent="reschedule", stage="details")
    if intent == "question":
        return reply("menu")

    # A wrong key or something unclear.
    mistakes = state["mistakes"] + 1
    if mistakes >= config.MAX_MISTAKES:
        return {**hand_over(f"{mistakes} wrong keys or unclear replies at the menu"), "mistakes": mistakes}
    if intent == "wrong_key":
        sorry = say("wrong_key", language, pressed=state["event"]["value"])
    else:
        sorry = say("unclear", language)
    return {"mistakes": mistakes, "say": spoken + [sorry, say("menu", language)]}
