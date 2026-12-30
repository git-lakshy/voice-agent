"""The fixed rules: time, danger, opt-out, FAQ checks and the training samples. No database needed."""

import json

import pytest

from app import config, llm, rag, safety
from app.messages import TEXTS
from app.schemas import CustomerReply, FaqAnswer
from app.slots import read_time


@pytest.mark.parametrize("words, slot", [
    ("2 to 4 PM", 3), ("2 se 4 baje", 3), ("दो से चार बजे", 3), ("4-6", 4), ("11 to 1", 2), ("10 am", 1),
    ("teen baje", 3), ("kal subah 10 baje", 1), ("3:30 pm", 3), ("at 10", 1), ("sham 4 se 6 baje", 4),
])
def test_exact_time_gives_one_slot(words, slot):
    assert read_time(words).slot == slot


@pytest.mark.parametrize("words, options", [
    ("Come sometime after lunch, maybe", [3, 4]), ("subah", [1, 2]), ("शाम को", [4]), ("3 to 5", [3, 4]),
    ("3 baje maybe", [3]), ("after 4 pm", [4]), ("whenever you can", [1, 2, 3, 4]), ("7 pm", [1, 2, 3, 4]),
])
def test_vague_time_gives_options_never_a_booking(words, options):
    choice = read_time(words)
    assert choice.slot is None and choice.options == options


def test_other_day_and_no_time():
    assert read_time("parso aana").other_day and read_time("next Friday").other_day
    assert read_time("near sector 4") == read_time(None)


@pytest.mark.parametrize("text", [
    "There is a burning smell", "jalne ki badbu aa rahi hai", "जलने की बदबू आ रही है", "धुआँ निकल रहा है",
    "it gives me a shock", "sparks from the plug", "current lag raha hai", "gas leak",
])
def test_danger_is_always_caught(text):
    assert "urgent" in safety.flags(text)


@pytest.mark.parametrize("text", [
    "Do not call me again", "stop calling me", "mujhe call mat karo", "मुझे फ़ोन मत कीजिए", "remove my number",
])
def test_opt_out_is_always_caught(text):
    assert "opt_out" in safety.flags(text)


@pytest.mark.parametrize("text", ["jaldi aana", "jal nahi aa raha", "AC gas refill", "near the fire station", "call me at 5"])
def test_ordinary_words_raise_no_flag(text):
    assert safety.flags(text) == []


def test_both_flags_together():
    assert safety.flags("Burning smell! And do not call me again") == ["urgent", "opt_out"]


@pytest.mark.parametrize("question", [
    "How much will the repair cost?", "repair ka kitna kharcha aayega?", "रिपेयर में कितना खर्च आएगा?", "AC gas refill ka price?",
])
def test_unknown_question_is_not_answered(question):
    assert rag.answer(question, "en")["known"] is False


@pytest.mark.parametrize("question, source", [
    ("What is the visit charge?", "visit-charge"), ("विज़िट चार्ज कितना है?", "visit-charge"),
    ("Can I pay by UPI?", "payment-methods"), ("Is there a warranty?", "repair-warranty"),
])
def test_known_question_is_answered_with_its_source(question, source):
    assert rag.answer(question, "en")["source"] == source


@pytest.mark.parametrize("bad", [
    FaqAnswer(answerable=True, answer="The visit charge is ₹199.", source="visit-charge"),  # wrong number
    FaqAnswer(answerable=True, answer="It is free.", source="made-up"),                     # passage we never gave
    FaqAnswer(answerable=True, answer="Yes.", source=None),                                 # no source
])
def test_model_answer_that_the_passage_does_not_support_is_dropped(monkeypatch, bad):
    monkeypatch.setattr(llm, "answer_from", lambda *_: bad)
    assert rag.answer("What is the visit charge?", "en") == {"known": False, "answer": None, "source": None}


def test_every_message_exists_in_three_languages():
    assert all(set(texts) == {"en", "hi", "hinglish"} for texts in TEXTS.values())


def test_training_samples_are_valid():
    rows = (config.ROOT / "data/training_samples.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(rows) == 10
    for row in rows:
        system, user, assistant = json.loads(row)["messages"]
        assert (system["role"], user["role"], assistant["role"]) == ("system", "user", "assistant")
        reply = CustomerReply.model_validate_json(assistant["content"])
        assert reply.preferred_time is None or reply.preferred_time in user["content"]
