"""Run calls: start one, send it customer events, and fail safely.

A phone provider's webhook would call start_call() and send_event(). The text
simulator in app/__main__.py calls the same two functions.
"""

import logging
from contextlib import contextmanager
from dataclasses import dataclass
from functools import lru_cache
from uuid import uuid4

import psycopg
from langgraph.types import Command
from langsmith import traceable

from app import config, db, log
from app.graph import with_postgres
from app.messages import say

logger = logging.getLogger("repair-voice-agent")


@dataclass
class Turn:
    """What the agent says next. done = the call is over."""
    call_id: str
    say: str
    done: bool = False
    outcome: str | None = None


class CallFailed(Exception):
    """Something broke. `say` is what the customer hears; the case is already with a person."""

    def __init__(self, reason: str, say: str):
        super().__init__(reason)
        self.say = say


@lru_cache(maxsize=1)
def graph():
    return with_postgres()


def _config(call_id: str) -> dict:
    return {"configurable": {"thread_id": call_id}, "run_name": "repair_call_turn",
            "metadata": {"call_id": call_id, "model": config.MODEL}, "tags": [config.MODEL]}


@contextmanager
def _one_at_a_time(call_id: str):
    """A PostgreSQL lock, so the same call is never processed twice at once.

    It uses its own connection. With one from the pool, many calls at once could each
    hold a connection for the lock and wait for ever for a second one to do the work.
    """
    with psycopg.connect(config.DATABASE_URL, autocommit=True, connect_timeout=5) as conn:
        conn.execute("SELECT pg_advisory_lock(hashtext(%s))", (call_id,))
        yield  # closing the connection releases the lock


def _turn(call_id: str) -> Turn:
    """Read the saved state: what the agent said last, and whether the call is over."""
    state = graph().get_state(_config(call_id))
    values = state.values
    log.save("transcripts", {
        "_id": call_id, "visit_id": values["visit_id"], "customer": values["name"], "language": values["language"],
        "outcome": values.get("outcome"), "details": values["details"],
        "turns": values["transcript"] + ([{"who": "agent", "text": " ".join(values["say"])}] if values["say"] else []),
    })
    return Turn(call_id, " ".join(values["say"]), done=db.call_status(call_id) != "in_progress", outcome=values.get("outcome"))


def _run(call_id: str, command) -> Turn:
    try:
        graph().invoke(command, _config(call_id))
        return _turn(call_id)
    except Exception as error:
        raise _fail_safe(call_id, error) from error


def _fail_safe(call_id: str, error: Exception) -> CallFailed:
    """The one net under everything: confirm nothing, keep the slot, tell a person, apologise."""
    reason = f"System error ({type(error).__name__}), nothing was confirmed: {str(error)[:150]}"
    logger.error("%s: %s", call_id, reason)
    visit_id, language = int(call_id.split("-")[1]), "en"
    log.decision(f"{call_id}:error", "system", "needs_human", reason, needs_human=True,
                 visit_id=visit_id, call_id=call_id)
    try:
        db.fail_call(call_id, reason)
        language = graph().get_state(_config(call_id)).values.get("language", "en")
    except Exception:  # PostgreSQL itself is down, so the MongoDB note above is the record
        logger.error("%s: PostgreSQL could not be updated either", call_id)
    return CallFailed(reason, say("system_error", language))


def start_call(visit_id: int) -> Turn:
    """Start the call, or pick it up again where it stopped."""
    call_id = f"call-{visit_id}-{config.tomorrow():%Y%m%d}"
    visit = db.open_call(call_id, visit_id)
    with _one_at_a_time(call_id):
        if graph().get_state(_config(call_id)).values:
            return _turn(call_id)
        return _run(call_id, {
            "call_id": call_id, "visit_id": visit_id, "visit_date": visit["visit_date"].isoformat(),
            "name": visit["name"], "appliance": visit["appliance"], "current_slot": visit["slot_id"],
            "language": visit["language"], "stage": "menu", "intent": None, "details": {}, "offered": [], "flags": [],
            "ready": False, "turns": 0, "no_answers": 0, "mistakes": 0, "asks": 0, "time_misses": 0, "outcome": None,
        })


def send_event(call_id: str, kind: str, value: str = "", event_id: str | None = None) -> Turn:
    """Handle one customer event: kind is key, text, no_answer or hang_up.

    Providers sometimes deliver an event twice. The same event_id is handled once.
    """
    event_id, value = event_id or uuid4().hex, value.strip()[:500]
    try:
        with _one_at_a_time(call_id):
            finished = db.call_status(call_id) != "in_progress"
            if finished or not db.save_response(event_id, call_id, kind, value):
                return _turn(call_id)
            waiting = graph().get_state(_config(call_id)).next == ("listen",)
            event = {"id": event_id, "kind": kind, "value": value}
            # Not waiting means a crash stopped the graph mid-turn: None continues from the last saved step.
            turn = _run(call_id, Command(resume=event) if waiting else None)
            db.mark_handled(event_id)
            return turn
    except (CallFailed, ValueError):
        raise
    except Exception as error:  # the databases failed before the graph could run
        raise _fail_safe(call_id, error) from error


@traceable(name="repair_call")
def play(visit_id: int, replies: list[tuple[str, str]], show=lambda who, text: None) -> Turn:
    """Play a scripted customer. One call becomes one LangSmith trace, red if the call failed."""
    turn = start_call(visit_id)
    show("agent", turn.say)
    for kind, value in [*replies, ("hang_up", ""), ("hang_up", "")]:  # the script ran out: the customer is gone
        if turn.done:
            break
        show("customer", value if kind == "text" else f"[presses {value}]" if kind == "key" else f"[{kind.replace('_', ' ')}]")
        turn = send_event(turn.call_id, kind, value)
        show("agent", turn.say or "[the call has ended]")
    return turn
