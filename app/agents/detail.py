"""Agent 2: collects the problem, a landmark and a time, and asks only for what is missing."""

from app import config, db
from app.agents.calling import hand_over
from app.messages import say
from app.slots import label, read_time
from app.state import CallState


def offer_times(state: CallState, key: str, wanted: list[int], **values) -> dict:
    """Offer open slots that fit what was asked, or else all open ones. A second miss goes to a person."""
    language, misses = state["language"], state["time_misses"] + 1
    open_now = db.open_slots(state["visit_date"])
    options = [slot for slot in sorted({*open_now, state["current_slot"]}) if slot in wanted] or open_now
    said = state["details"].get("preferred_time") or ""
    if not options:
        return hand_over(f'Wants another time ("{said}") but tomorrow is full')
    if misses >= config.MAX_TIME_MISSES:
        return hand_over(f'No exact, open time after {misses} tries. Last said: "{said}"')
    text = say(key, language, options=", ".join(label(s, language) for s in options), **values)
    # From here on their booked time no longer stands: they need a new one, even if they pressed 1.
    return {"time_misses": misses, "offered": options, "intent": "reschedule", "say": state["say"] + [text]}


def detail_agent(state: CallState) -> dict:
    reading, language = state["reading"], state["language"]
    details, intent = dict(state["details"]), state["intent"]
    if reading["intent"] in ("reschedule", "no") and intent == "confirm":  # "no" = the booked time does not suit
        intent = "reschedule"
        details.pop("slot_id", None)

    for field in ("appliance_problem", "address_landmark", "preferred_time"):
        if reading[field]:
            details[field] = reading[field]
    state = {**state, "details": details, "say": state.get("say", [])}
    update = {"details": details, "intent": intent, "ready": False}

    # 1. Settle the time. The model only quoted the words; read_time() decides the slot.
    choice = read_time(reading["preferred_time"])
    if choice.other_day:
        return {**update, **hand_over(f'Wants a day other than tomorrow: "{reading["preferred_time"]}"')}
    fits_already = intent == "confirm" and state["current_slot"] in choice.options
    if choice.vague and not fits_already:  # "tomorrow morning" needs no question if they are booked at 9
        return {**update, **offer_times(state, "time_vague", choice.options)}
    accepted = reading["intent"] in ("yes", "confirm") and len(state["offered"]) == 1
    slot = choice.slot or (state["offered"][0] if accepted else None)
    if slot:
        if slot != state["current_slot"] and slot not in db.open_slots(state["visit_date"]):
            return {**update, **offer_times(state, "time_full", [], time=label(slot, language))}
        details["slot_id"] = slot
        update["offered"] = []

    # 2. Ask for whatever is still missing.
    questions = []
    if not details.get("appliance_problem"):
        questions.append(say("ask_problem", language, appliance=state["appliance"]))
    if not details.get("address_landmark"):
        questions.append(say("ask_landmark", language))
    if not details.get("slot_id"):
        if intent == "reschedule":
            options = state["offered"] or db.open_slots(state["visit_date"])
            if not options:
                return {**update, **hand_over("Wants another time but tomorrow is full")}
            questions.append(say("ask_new_time", language, options=", ".join(label(s, language) for s in options)))
        elif questions:  # their booked time stands unless they ask for another
            questions.append(say("ask_same_time", language, time=label(state["current_slot"], language)))

    if not questions:
        return {**update, "ready": True}  # everything is known: on to the decision agent
    if state["asks"] >= config.MAX_ASKS:
        if intent == "reschedule" and not details.get("slot_id"):
            return {**update, **hand_over(f"No time chosen after {state['asks']} questions")}
        return {**update, "ready": True}  # the visit can go ahead; the reason names what is missing
    if reading["intent"] == "unclear":
        questions.insert(0, say("unclear", language))
    asked = 0 if reading["intent"] == "question" else 1  # their question should not use up a try
    return {**update, "asks": state["asks"] + asked, "say": state["say"] + questions}
