"""Agent 3: decides every visit, gives a one-line reason and builds tomorrow's schedule.

These choices are plain code. A model never books, cancels or clears a warning.
"""

from app import config, db, log
from app.agents.detail import offer_times
from app.messages import say
from app.slots import label
from app.state import CallState


def _confirmed_reason(state: CallState, slot_id: int) -> str:
    details = state["details"]
    missing = [name for key, name in (("appliance_problem", "problem"), ("address_landmark", "landmark"))
               if not details.get(key)]
    if slot_id != state["current_slot"]:
        reason = f"Moved to {label(slot_id)} because it was open (was {label(state['current_slot'])})"
    else:
        reason = state.get("reason") or f"Confirmed for the booked time, {label(slot_id)}"
    return reason + (f" (still missing: {', '.join(missing)})" if missing else "")


def _line_is_open(state: CallState) -> bool:
    return state["event"]["kind"] in ("key", "text")


def decision_agent(state: CallState) -> dict:
    """Settle this visit. The database write comes first, so we never announce what was not saved."""
    visit_id, language, details = state["visit_id"], state["language"], state["details"]
    spoken, outcome, reason = state.get("say", []), state.get("outcome"), state.get("reason", "")
    saved = {"problem": details.get("appliance_problem"), "landmark": details.get("address_landmark"),
             "call_id": state["call_id"]}

    if "opt_out" in state["flags"]:
        db.stop_calls(visit_id)
    if "urgent" in state["flags"]:
        outcome, reason = "needs_human", f'Possible danger reported: "{state["event"]["value"]}"'
    elif "opt_out" in state["flags"]:
        outcome, reason = "needs_human", "Asked for no more calls, so a person must settle the visit without phoning"
    elif state["turns"] >= config.MAX_TURNS and not outcome:
        outcome, reason = "needs_human", f"Not settled after {state['turns']} replies"

    if outcome == "needs_human":  # the slot stays held until a person decides
        db.settle(visit_id, "needs_human", reason, outcome=outcome, **saved)
        return {"outcome": outcome, "reason": reason}

    if outcome == "cancelled":
        db.settle(visit_id, "cancelled", reason, outcome=outcome, **saved)
        spoken = spoken + [say("cancelled", language)]
    else:
        slot_id = details.get("slot_id") or state["current_slot"]
        outcome = "confirmed" if slot_id == state["current_slot"] else "rescheduled"
        reason = _confirmed_reason(state, slot_id)
        try:
            booked = db.settle(visit_id, "confirmed", reason, slot_id=slot_id, outcome=outcome, **saved)
        except db.SlotTaken:  # someone else took it a moment ago
            details = {key: value for key, value in details.items() if key != "slot_id"}
            update = offer_times({**state, "details": details, "say": spoken}, "time_full", [],
                                 time=label(slot_id, language))
            if update.get("outcome"):
                db.settle(visit_id, "needs_human", update["reason"], outcome="needs_human", **saved)
            return {"details": details, "ready": False, **update}
        noted = ", ".join(str(v) for v in (saved["problem"], saved["landmark"]) if v)
        spoken = spoken + [say("confirmed", language, time=label(slot_id, language), technician=booked["technician"])]
        spoken += [say("read_back", language, details=noted)] if noted else []

    log.decision(f"{state['call_id']}:visit", "decision", outcome, reason, visit_id=visit_id, call_id=state["call_id"])
    return {"outcome": outcome, "reason": reason, "say": spoken if _line_is_open(state) else []}


def human_handoff(state: CallState) -> dict:
    """Put the case in the queue people work from, urgent ones first, and tell the customer."""
    urgent = "urgent" in state["flags"]
    log.decision(
        f"{state['call_id']}:visit", "decision", "needs_human", state["reason"], needs_human=True,
        priority=1 if urgent else 0, visit_id=state["visit_id"], call_id=state["call_id"],
        customer=state["name"], last_words=state["event"]["value"], may_phone="opt_out" not in state["flags"],
        details=state["details"],
    )
    if not _line_is_open(state):
        return {"say": []}
    key = "urgent" if urgent else "opted_out" if "opt_out" in state["flags"] else "handoff"
    return {"say": state.get("say", []) + [say(key, state["language"], appliance=state["appliance"])]}


def fill_schedule(visit_date) -> list[dict]:
    """Give open slots to the waiting list and log why each person was or was not placed."""
    results = db.fill_from_waiting_list(visit_date)
    for item in results:
        log.decision(f"{visit_date}:waiting:{item['waiting_id']}", "decision",
                     "placed" if item["visit_id"] else "still_waiting", item["reason"],
                     visit_id=item["visit_id"], customer=item["customer"])
    return results


def build_schedule(state: CallState) -> dict:
    """Runs after the last call, so booked customers choose before the waiting list does."""
    fill_schedule(state["visit_date"])
    return {}


def resolve(visit_id: int, choice: str) -> dict:
    """A person settles a case that was handed to them."""
    status = {"confirm": "confirmed", "cancel": "cancelled"}[choice]
    visit = db.query("SELECT visit_date, status FROM visits WHERE id = %s", (visit_id,))
    if not visit or visit[0]["status"] != "needs_human":
        raise ValueError(f"Visit {visit_id} is not waiting for a person")
    db.settle(visit_id, status, f"A team member chose to {choice} it")
    log.mongo().decisions.update_many({"visit_id": visit_id, "needs_human": True}, {"$set": {"resolved": True}})
    if status == "cancelled" and db.calls_left(visit[0]["visit_date"]) == 0:
        fill_schedule(visit[0]["visit_date"])
    return {"visit_id": visit_id, "status": status}
