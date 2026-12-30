"""Whole calls through the graph and both databases."""

import pytest

from app import calls, cases, config, db, log
from app.agents import decision

DAY = f"{config.tomorrow():%Y%m%d}"


def visit(number):
    return db.query("SELECT v.*, s.slot_id FROM visits v LEFT JOIN schedule s ON s.visit_id = v.id WHERE v.id = %s", (number,))[0]


@pytest.mark.parametrize("number", cases.CASES)
def test_case(fresh, number):
    calls.play(number, cases.CASES[number]["replies"])
    assert cases.check(number) == []


def test_whole_day(fresh):
    for number, case in cases.CASES.items():
        calls.play(number, case["replies"])
    assert {n: cases.check(n) for n in cases.CASES if cases.check(n)} == {}
    placed = db.query("SELECT id FROM waiting_list WHERE visit_id IS NOT NULL ORDER BY id")
    assert [row["id"] for row in placed] == [1, 3]  # the last call triggered this
    assert log.human_cases()[0]["visit_id"] == 6    # urgent comes first
    assert log.mongo().transcripts.count_documents({}) == 10


def test_actually_not_home_then_silence_is_not_confirmed(fresh):
    calls.play(3, [("key", "1"), ("text", "Actually, I will not be home")])
    assert visit(3)["status"] == "needs_human"


def test_a_time_they_are_not_home_is_never_booked(fresh):
    calls.send_event(calls.start_call(1).call_id, "key", "3")
    turn = calls.send_event("call-1-" + DAY, "text", "I will not be home 4 to 6 PM")
    assert not turn.done and "have not confirmed" in turn.say and visit(1)["slot_id"] == 1


def test_pressing_1_then_hanging_up_stays_confirmed(fresh):
    calls.play(1, [("key", "1")])
    assert visit(1)["status"] == "confirmed"


def test_asking_for_a_full_slot_then_hanging_up_is_not_confirmed(fresh):
    calls.play(1, [("key", "1"), ("text", "Can you come 2 to 4 PM")])
    assert visit(1)["status"] == "needs_human" and visit(1)["slot_id"] == 1


def test_a_vague_time_that_fits_the_booking_keeps_it(fresh):
    calls.play(1, [("key", "1"), ("text", "Kal subah theek hai"), ("text", "Machine leak kar rahi hai, mandir ke paas")])
    assert visit(1)["status"] == "confirmed" and visit(1)["slot_id"] == 1


def test_no_to_the_booked_time_is_never_confirmed(fresh):
    calls.play(1, [("key", "1"), ("text", "no"), ("text", "asdf"), ("text", "qwerty")])
    assert visit(1)["status"] == "needs_human"


def test_spoken_cancel_is_checked_first(fresh):
    turn = calls.start_call(1)
    turn = calls.send_event(turn.call_id, "text", "please cancel it")
    assert not turn.done and visit(1)["status"] == "booked"
    calls.send_event(turn.call_id, "key", "2")
    assert visit(1)["status"] == "cancelled" and visit(1)["slot_id"] is None


def test_three_wrong_keys_go_to_a_person(fresh):
    calls.play(1, [("key", "7"), ("key", "9"), ("key", "0")])
    assert visit(1)["status"] == "needs_human"


def test_another_day_goes_to_a_person(fresh):
    calls.play(1, [("key", "3"), ("text", "Parso aa jao")])
    assert visit(1)["status"] == "needs_human" and visit(1)["slot_id"] == 1


def test_pressing_3_then_1_keeps_the_booked_time(fresh):
    calls.play(1, [("key", "3"), ("key", "1"), ("text", "It is not draining, near City Mall")])
    assert visit(1)["status"] == "confirmed" and visit(1)["slot_id"] == 1


def test_danger_with_opt_out_does_both(fresh):
    calls.play(6, [("text", "Burning smell! And do not call me again")])
    case = log.human_cases()[0]
    assert case["priority"] == 1 and case["may_phone"] is False
    with pytest.raises(db.DoNotCall):
        calls.start_call(6)


def test_a_call_cannot_go_on_for_ever(fresh):
    turn = calls.start_call(1)
    for _ in range(config.MAX_TURNS):
        turn = calls.send_event(turn.call_id, "text", "What is the visit charge?")
    assert turn.done and visit(1)["status"] == "needs_human"


def test_a_person_can_settle_a_case(fresh):
    calls.play(8, cases.CASES[8]["replies"])
    decision.resolve(8, "cancel")
    assert visit(8)["slot_id"] is None and log.human_cases() == []
    with pytest.raises(ValueError):
        decision.resolve(8, "cancel")
