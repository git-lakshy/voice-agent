"""Rule-based stand-in for the model. NOT AI.

It lets the graph, databases and tests run without an API key. It knows common
phrases in English, Hindi and Hinglish and nothing more.
"""

import re

from app import config
from app.schemas import CustomerReply, FaqAnswer
from app.slots import read_time

INTENTS = [  # first match wins
    ("cancel", r"\bcancel\b|\b(visit|repair) nahi chahiye\b|कैंसल|रद्द"),
    ("not_home", r"\b(not|won'?t) be (at )?home\b|\bghar (par|pe) nahi\b|घर पर नहीं"),
    ("reschedule", r"\breschedul\w*|\b(change|another|different) (the )?time\b|\btime (badal|change)|समय बदल"),
    ("confirm", r"\bconfirm\w*|\baa jao\b|\baa jaiye\b|पक्की|आ जाइए"),
    ("yes", r"^\W*(yes|yeah|ok(ay)?|haan|han|theek hai|thik hai|sure|हाँ|हां|ठीक है)\b"),
    ("no", r"^\W*(no|nahi|नहीं)\W*$"),
]
QUESTION = re.compile(r"\?|\b(how much|kitna|kitne|kya hai|what is|do you)\b|कितना|क्या है", re.I)
LANDMARK = re.compile(
    r"\b(?:near|opposite|behind|beside)\s+(?:the\s+)?([^,.?;]+)|([^,.?;]+?)\s+(?:ke paas|ke pass|ke saamne)|([^,.।?;]+?)\s+के (?:पास|सामने)", re.I)
PROBLEM = re.compile(
    r"\bnot \w+ing\b|\bleak|\bnois|\bstopped\b|\bbroken\b|\bkharab\b|\bnahi (kar|ho|nikal)|\bthanda nahi|\bgaram nahi"
    r"|ख़राब|खराब|ठंडा नहीं|गरम नहीं|नहीं (कर|हो|निकल)|आवाज़", re.I)
HINGLISH = re.compile(r"\b(ko|kal|aana|aao|shaam|subah|dopahar|hai|hain|nahi|haan|theek|ke|ki|ka|se|baje|mein|kar|raha|rahi|chahiye|kitna)\b", re.I)


def read_reply(text: str) -> CustomerReply:
    if config.MODEL == "offline-broken":
        from app.llm import ModelError
        raise ModelError("Simulated outage: the offline stand-in was told to fail")

    parts = [p.strip() for p in re.split(r"[,.;?।]|\band\b|\baur\b|और", text) if p.strip()]
    landmark = LANDMARK.search(text)
    landmark = next((g.strip() for g in landmark.groups() if g), None) if landmark else None
    problem = next((p for p in parts if PROBLEM.search(p)), None)
    choice = read_time(text)
    said_time = choice.slot or choice.options or choice.other_day
    asked = QUESTION.search(text)
    question = next((q.strip() for q in re.findall(r"[^.,?।]*\?", text)), text) if asked else None

    intent = next((name for name, pattern in INTENTS if re.search(pattern, text, re.I)), None)
    if intent in (None, "yes") and (problem or landmark or said_time):
        intent = "give_details"
    if intent is None:
        intent = "question" if question else "unclear"
    return CustomerReply(
        intent=intent, appliance_problem=problem, address_landmark=landmark,
        preferred_time=text if said_time else None, question=question,
        language="hi" if re.search(r"[\u0900-\u097F]", text) else "hinglish" if HINGLISH.search(text) else "en",
    )


def answer_from(passages: list[dict], language: str) -> FaqAnswer:
    """Give the best passage word for word, but only when it is a close match."""
    best = passages[0]
    if best["score"] < 0.55:
        return FaqAnswer(answerable=False, answer=None, source=None)
    answer = best["hindi"] if language == "hi" else best["answer"]
    return FaqAnswer(answerable=True, answer=answer, source=best["id"])
