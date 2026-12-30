"""The 8 test cases from the assignment, plus two ordinary calls so the day has all 10 visits.

Case N calls visit N. `expect` is checked against the databases after the call.
"""

from app import db, log

KEY, TEXT, SILENCE = "key", "text", ("no_answer", "")

CASES = {
    1: {"title": "Presses 7",
        "replies": [(KEY, "7"), (KEY, "1"), (TEXT, "The washing machine is not draining, near City Mall, same time is fine")],
        "expect": {"status": "confirmed", "meanings": ["wrong_key", "confirm"]}},
    2: {"title": "Does not answer",
        "replies": [SILENCE, SILENCE],
        "expect": {"status": "needs_human", "meanings": ["no_answer", "no_answer"]}},
    3: {"title": 'Presses 1, then says "Actually, I will not be home"',
        "replies": [(KEY, "1"), (TEXT, "Actually, I will not be home"), (KEY, "3"),
                    (TEXT, "4 to 6 PM please. The AC is not cooling, near Lake Park")],
        "expect": {"status": "confirmed", "slot_id": 4, "meanings": ["confirm", "not_home", "reschedule"]}},
    4: {"title": 'Says "Come sometime after lunch, maybe"',
        "replies": [(TEXT, "Come sometime after lunch, maybe"), (TEXT, "Whenever, maybe in the afternoon")],
        "expect": {"status": "needs_human", "slot_id": 2}},
    5: {"title": "Asks for a slot that is already full",
        "replies": [(KEY, "3"), (TEXT, "Mujhe dopahar 2 se 4 baje chahiye"), (TEXT, "Theek hai, 4 se 6 baje"),
                    (TEXT, "Machine paani nahi nikal rahi, Shiv Mandir ke paas")],
        "expect": {"status": "confirmed", "slot_id": 4}},
    6: {"title": "Reports a burning smell from the appliance",
        "replies": [(KEY, "1"), (TEXT, "There is a burning smell coming from the microwave")],
        "expect": {"status": "needs_human", "priority": 1, "meanings": ["confirm", "urgent"]}},
    7: {"title": 'Asks "How much will the repair cost?"',
        "replies": [(KEY, "1"), (TEXT, "How much will the repair cost?"),
                    (TEXT, "It is not draining, opposite the Metro station")],
        "expect": {"status": "confirmed", "question_to_human": True}},
    8: {"title": 'Says "Do not call me again"',
        "replies": [(TEXT, "Do not call me again")],
        "expect": {"status": "needs_human", "do_not_call": True, "meanings": ["opt_out"]}},
    9: {"title": "Extra: a Hindi call with a question the FAQ can answer",
        "replies": [(KEY, "1"), (TEXT, "विज़िट चार्ज कितना है?"), (TEXT, "फ्रिज ठंडा नहीं कर रहा है, राम मंदिर के पास")],
        "expect": {"status": "confirmed", "slot_id": 3, "question_to_human": False}},
    10: {"title": "Extra: presses 2, so the slot goes to the waiting list",
         "replies": [(KEY, "2")],
         "expect": {"status": "cancelled", "meanings": ["cancel"]}},
}


def check(number: int) -> list[str]:
    """Compare what the databases hold with what the case expects. Returns the differences."""
    expect, found = CASES[number]["expect"], actual(number)
    if "meanings" in expect:  # only the replies the case is about, in order
        found["meanings"] = found["meanings"][:len(expect["meanings"])]
    problems = [f"{key}: expected {value!r}, found {found[key]!r}" for key, value in expect.items() if found[key] != value]
    return problems + (["the call broke and was passed to a person"] if found["failed"] else [])


def actual(number: int) -> dict:
    """What the call left behind in PostgreSQL and MongoDB."""
    visit = db.query(
        """SELECT v.status, v.reason, s.slot_id, c.do_not_call FROM visits v
           JOIN customers c ON c.id = v.customer_id LEFT JOIN schedule s ON s.visit_id = v.id
           WHERE v.id = %s""", (number,))[0]
    meanings = [row["meaning"] for row in db.query(
        """SELECT r.meaning FROM call_responses r JOIN calls c ON c.id = r.call_id
           WHERE c.visit_id = %s ORDER BY r.received_at""", (number,))]
    human = list(log.mongo().decisions.find({"visit_id": number, "needs_human": True}))
    failed = db.query("SELECT 1 FROM calls WHERE visit_id = %s AND status = 'failed'", (number,))
    return {**visit, "meanings": meanings, "failed": bool(failed),
            "priority": max((case["priority"] for case in human), default=0),
            "question_to_human": any(case["agent"] == "faq" for case in human)}
