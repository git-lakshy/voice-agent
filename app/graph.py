"""The LangGraph graph that joins the three agents.

One graph run is one phone call. "listen" pauses the graph with interrupt() until
the customer does something, and PostgreSQL keeps the state while it waits.
"""

from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from app import config, db, llm, log, rag, safety
from app.agents.calling import calling_agent
from app.agents.decision import build_schedule, decision_agent, human_handoff
from app.agents.detail import detail_agent
from app.messages import say
from app.slots import customers_own_words
from app.state import CallState

KEYS = {"1": "confirm", "2": "cancel", "3": "reschedule"}
NOTHING_SAID = {"appliance_problem": None, "address_landmark": None, "preferred_time": None, "question": None}


def listen(state: CallState) -> dict:
    """Say the agent's words, then wait. This node has no side effects because LangGraph re-runs it on resume."""
    event = interrupt({"say": state["say"]})
    return {
        "event": event, "turns": state["turns"] + 1, "say": [],
        "transcript": [{"who": "agent", "text": " ".join(state["say"])},
                       {"who": "customer", "kind": event["kind"], "text": event["value"]}],
    }


def understand(state: CallState) -> dict:
    """Give the event a meaning: keys by table, danger and opt-out by rule, other words by the model."""
    event, language, flags = state["event"], state["language"], []
    if event["kind"] != "text":
        intent = event["kind"] if event["kind"] != "key" else KEYS.get(event["value"], "wrong_key")
        reading = {"intent": intent, **NOTHING_SAID}
    else:
        text = event["value"]
        flags = safety.flags(text)
        if flags:  # no model call: a rule has already decided
            reading = {"intent": flags[0], **NOTHING_SAID}
            language = llm.detect_language(text, None, language)
        else:
            agent_said = state["transcript"][-2]["text"]
            reading = llm.read_reply(text, agent_said).model_dump()
            reading["preferred_time"] = customers_own_words(reading["preferred_time"], text)
            if reading["intent"] == "question" and not reading["question"]:
                reading["question"] = text
            language = llm.detect_language(text, reading["language"], language)
            if reading["intent"] in ("urgent", "opt_out"):  # the model may raise a warning too
                flags = [reading["intent"]]
            elif safety.says_not_home(text) and reading["intent"] != "cancel":
                reading["intent"] = "not_home"
        log.save("extractions", {
            "_id": event["id"], "call_id": state["call_id"], "visit_id": state["visit_id"],
            "text": text, "json": reading, "read_by": "safety rule" if flags and "language" not in reading else config.MODEL,
        })
    db.save_meaning(event["id"], reading["intent"])
    return {"reading": reading, "flags": flags, "language": language}


def answer_question(state: CallState) -> dict:
    """Answer from the FAQ and price list, or say we do not know and ask a person to reply."""
    question, language = state["reading"]["question"], state["language"]
    result = rag.answer(question, language)
    key = f"{state['call_id']}:question:{state['turns']}"
    about = {"visit_id": state["visit_id"], "call_id": state["call_id"], "customer": state["name"], "question": question}
    if result["known"]:
        log.decision(key, "faq", "answered", f"The FAQ entry \"{result['source']}\" states the answer", **about)
        return {"say": [result["answer"]]}
    log.decision(key, "faq", "needs_human", "The FAQ and price list do not have this answer", needs_human=True, **about)
    return {"say": [say("unknown_answer", language)]}


# ---- Conditional routing ----

def agent_for_stage(state: CallState) -> str:
    """Collecting details? The detail agent, except for replies that change the plan itself."""
    intent = state["reading"]["intent"]
    if state["stage"] == "menu" or intent in ("cancel", "not_home", "no_answer", "hang_up", "wrong_key"):
        return "calling_agent"
    if state["event"]["value"] == "1" and state["intent"] == "reschedule" and not state["offered"]:
        return "calling_agent"  # pressed 3, then 1: keep the booked time after all
    return "detail_agent"


def after_understand(state: CallState) -> str:
    if state["flags"] or state["turns"] >= config.MAX_TURNS:
        return "decision_agent"
    if state["reading"]["question"]:
        return "answer_question"
    return agent_for_stage(state)


def after_calling(state: CallState) -> str:
    if state.get("outcome"):
        return "decision_agent"
    just_chose = state.get("event") and state["stage"] == "details" and state["reading"]["intent"] != "wrong_key"
    return "detail_agent" if just_chose else "listen"


def after_detail(state: CallState) -> str:
    return "decision_agent" if state.get("outcome") or state["ready"] else "listen"


def after_decision(state: CallState) -> str:
    if not state.get("outcome"):
        return "listen"  # the slot was taken a moment ago, so another one was offered
    if state["outcome"] == "needs_human":
        return "human_handoff"
    return after_handoff(state)


def after_handoff(state: CallState) -> str:
    return "build_schedule" if db.calls_left(state["visit_date"]) == 0 else END


def build_graph(checkpointer=None):
    graph = StateGraph(CallState)
    for node in (calling_agent, listen, understand, answer_question, detail_agent,
                 decision_agent, human_handoff, build_schedule):
        graph.add_node(node.__name__, node)
    graph.add_edge(START, "calling_agent")
    graph.add_conditional_edges("calling_agent", after_calling, ["listen", "detail_agent", "decision_agent"])
    graph.add_edge("listen", "understand")
    graph.add_conditional_edges(
        "understand", after_understand, ["calling_agent", "detail_agent", "answer_question", "decision_agent"])
    graph.add_conditional_edges("answer_question", agent_for_stage, ["calling_agent", "detail_agent"])
    graph.add_conditional_edges("detail_agent", after_detail, ["listen", "decision_agent"])
    graph.add_conditional_edges("decision_agent", after_decision, ["listen", "human_handoff", "build_schedule", END])
    graph.add_conditional_edges("human_handoff", after_handoff, ["build_schedule", END])
    graph.add_edge("build_schedule", END)
    return graph.compile(checkpointer=checkpointer)


def with_postgres():
    """The graph with its state saved in PostgreSQL, so a restart does not lose a call."""
    return build_graph(PostgresSaver(db.pool()))
