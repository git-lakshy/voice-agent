"""The live model path (LangChain, structured output, retries) against a stub server.

The stub speaks the OpenAI protocol on this machine. It proves our code handles
good, invalid and failed responses. It does not prove how well a real model reads.
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from app import calls, config, db, llm

GOOD = {"intent": "give_details", "appliance_problem": "not draining", "address_landmark": "City Mall",
        "preferred_time": None, "question": None, "language": "en"}


@pytest.fixture
def stub(monkeypatch):
    """Answers with stub.answers in order, repeating the last one. An int is an HTTP error."""
    class Handler(BaseHTTPRequestHandler):
        answers, requests = [], []

        def do_POST(self):
            self.requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
            body = json.dumps({"error": {"message": "stub error"}} if isinstance(answer, int) else {
                "id": "1", "object": "chat.completion", "created": 0, "model": "stub",
                "choices": [{"index": 0, "finish_reason": "stop", "message": {
                    "role": "assistant", "content": answer if isinstance(answer, str) else json.dumps(answer)}}],
            }).encode()
            self.send_response(answer if isinstance(answer, int) else 200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("OPENAI_API_KEY", "not-a-real-key")
    monkeypatch.setenv("OPENAI_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1")
    monkeypatch.setattr(config, "MODEL", "openai:stub")
    monkeypatch.setattr(config, "MODEL_RPM", 6000)
    llm.chat_model.cache_clear()
    yield Handler
    server.shutdown()
    llm.chat_model.cache_clear()


def test_valid_json_becomes_a_customer_reply(stub):
    stub.answers = [GOOD]
    assert llm.read_reply("It is not draining, near City Mall", "").appliance_problem == "not draining"
    assert stub.requests[-1]["response_format"]["type"] == "json_schema"


def test_invalid_json_gets_one_more_try(stub):
    stub.answers = ["not json", GOOD]
    assert llm.read_reply("hello", "").intent == "give_details"


@pytest.mark.parametrize("answer", ["not json", {**GOOD, "intent": "book_everything"}, 400])
def test_bad_answers_end_in_model_error(stub, answer):
    stub.answers = [answer]
    with pytest.raises(llm.ModelError):
        llm.read_reply("hello", "")


@pytest.mark.parametrize("words, model_says", [
    ("Come sometime after lunch, maybe", "5 PM"),  # an invented time
    ("5 PM, maybe", "5 PM"),                       # the "maybe" left out
])
def test_the_model_cannot_choose_a_slot(stub, fresh, words, model_says):
    """4 to 6 PM is open, so trusting the model here would book it."""
    stub.answers = [{**GOOD, "intent": "reschedule", "preferred_time": model_says}]
    turn = calls.start_call(4)
    turn = calls.send_event(turn.call_id, "text", words)
    assert not turn.done and "exact time" in turn.say
    assert db.query("SELECT slot_id FROM schedule WHERE visit_id = 4")[0]["slot_id"] == 2


def test_the_model_can_raise_an_alarm_that_the_rules_missed(stub, fresh):
    stub.answers = [{**GOOD, "intent": "urgent"}]
    assert calls.play(6, [("text", "the plug has gone black and very hot")]).outcome == "needs_human"
