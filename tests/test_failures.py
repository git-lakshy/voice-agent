"""Races, repeated events and broken dependencies."""

from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest

from app import calls, cases, config, db, log, rag

DATE = config.tomorrow().isoformat()
DEAD_POSTGRES, DEAD_MONGO = "postgresql://agent:agent@127.0.0.1:1/repair", "mongodb://127.0.0.1:1"


def slot_of(visit_id):
    rows = db.query("SELECT slot_id FROM schedule WHERE visit_id = %s", (visit_id,))
    return rows[0]["slot_id"] if rows else None


# ---- Double booking ----

def test_postgres_itself_refuses_a_double_booking(fresh):
    db.query("INSERT INTO visits (id, customer_id, visit_date, appliance) VALUES (99, 11, %s, 'geyser')", (DATE,))
    with pytest.raises(psycopg.errors.UniqueViolation):
        db.query("INSERT INTO schedule VALUES (%s, 1, 1, 99)", (DATE,))  # Ravi at 9 AM is visit 1


def test_nine_customers_race_for_two_places(fresh):
    def move(visit_id):
        try:
            db.settle(visit_id, "confirmed", "race", slot_id=4)
            return True
        except db.SlotTaken:
            return False

    with ThreadPoolExecutor(9) as threads:
        won = list(threads.map(move, range(1, 10)))
    assert sum(won) == 2  # Ravi's 4 PM is visit 10, so only Sunita and Imran were free
    assert len(db.query("SELECT 1 FROM schedule WHERE slot_id = 4")) == 3
    assert all(slot_of(v) == (v + 2) // 3 for v, ok in enumerate(won, 1) if not ok)  # losers keep their old slot


def test_slot_taken_between_offer_and_booking_offers_another(fresh):
    turn = calls.start_call(1)
    calls.send_event(turn.call_id, "key", "3")
    calls.send_event(turn.call_id, "text", "4 to 6 PM")  # open at this moment
    db.settle(4, "confirmed", "someone else", slot_id=4)
    db.settle(5, "confirmed", "someone else", slot_id=4)
    turn = calls.send_event(turn.call_id, "text", "It is not draining, near City Mall")
    assert not turn.done and "is full" in turn.say and slot_of(1) == 1
    turn = calls.send_event(turn.call_id, "text", "11 to 1 then")
    assert turn.outcome == "rescheduled" and slot_of(1) == 2


def test_waiting_list_filled_twice_at_once_places_each_person_once(fresh):
    db.settle(1, "cancelled", "test")
    with ThreadPoolExecutor(4) as threads:
        list(threads.map(lambda _: db.fill_from_waiting_list(DATE), range(4)))
    assert len(db.query("SELECT 1 FROM visits WHERE source = 'waiting_list'")) == 1


def test_all_ten_calls_at_the_same_moment(fresh):
    """Who gets which slot depends on timing. These things must hold whatever the order."""
    with ThreadPoolExecutor(10) as threads:
        turns = list(threads.map(lambda n: calls.play(n, cases.CASES[n]["replies"]), cases.CASES))
    assert all(turn.done for turn in turns) and db.calls_left(DATE) == 0
    assert db.query("SELECT 1 FROM calls WHERE status <> 'completed'") == []
    unplaced = db.query("SELECT 1 FROM visits v WHERE status <> 'cancelled' AND NOT EXISTS (SELECT 1 FROM schedule WHERE visit_id = v.id)")
    assert unplaced == []
    open_now = set(db.open_slots(DATE))  # nobody is left waiting for a slot that is open
    assert not [w for w in db.query("SELECT slot_ids FROM waiting_list WHERE visit_id IS NULL") if open_now & set(w["slot_ids"])]


# ---- Repeated events ----

def test_the_same_event_five_times_at_once_counts_once(fresh):
    turn = calls.start_call(1)
    with ThreadPoolExecutor(5) as threads:
        turns = list(threads.map(lambda _: calls.send_event(turn.call_id, "key", "7", event_id="e1"), range(5)))
    assert len({t.say for t in turns}) == 1
    assert calls.graph().get_state(calls._config(turn.call_id)).values["mistakes"] == 1
    assert len(db.query("SELECT 1 FROM call_responses")) == 1


def test_starting_a_call_twice_does_not_restart_it(fresh):
    calls.send_event(calls.start_call(1).call_id, "key", "1")
    assert "What is wrong" in calls.start_call(1).say


def test_event_after_the_call_ended_changes_nothing(fresh):
    turn = calls.start_call(10)
    calls.send_event(turn.call_id, "key", "2")
    assert calls.send_event(turn.call_id, "key", "1").outcome == "cancelled"


def test_a_crash_mid_turn_continues_when_the_event_is_sent_again(fresh, monkeypatch):
    turn = calls.start_call(1)
    calls.send_event(turn.call_id, "key", "1")

    def crash(*_):
        raise KeyboardInterrupt  # like killing the process: nothing gets a chance to clean up

    with monkeypatch.context() as patch:
        patch.setattr(rag, "answer", crash)
        with pytest.raises(KeyboardInterrupt):
            calls.send_event(turn.call_id, "text", "What is the visit charge?", event_id="e2")
    turn = calls.send_event(turn.call_id, "text", "What is the visit charge?", event_id="e2")
    assert "₹299" in turn.say and not turn.done


# ---- Broken dependencies ----

def test_model_down_confirms_nothing_and_tells_a_person(fresh, monkeypatch):
    turn = calls.start_call(4)
    monkeypatch.setattr(config, "MODEL", "offline-broken")
    with pytest.raises(calls.CallFailed) as failure:
        calls.send_event(turn.call_id, "text", "haan theek hai")
    assert "not been confirmed" in failure.value.say
    assert db.query("SELECT status FROM visits WHERE id = 4")[0]["status"] == "needs_human"
    assert slot_of(4) == 2 and log.human_cases()[0]["visit_id"] == 4
    assert db.query("SELECT value FROM call_responses")[0]["value"] == "haan theek hai"  # their words are kept
    assert calls.send_event(turn.call_id, "key", "1").done  # the failed call stays closed


def test_keys_danger_and_opt_out_work_without_the_model(fresh, monkeypatch):
    monkeypatch.setattr(config, "MODEL", "offline-broken")
    assert calls.play(10, [("key", "2")]).outcome == "cancelled"
    assert calls.play(6, [("text", "burning smell")]).outcome == "needs_human"
    assert db.query("SELECT status FROM calls WHERE visit_id = 6")[0]["status"] == "completed"


def test_postgres_down_is_never_reported_as_booked(fresh, monkeypatch):
    turn = calls.start_call(1)
    calls.send_event(turn.call_id, "key", "1")
    last_words = ("text", "It is not draining, near City Mall", "e3")

    with monkeypatch.context() as patch:
        patch.setattr(config, "DATABASE_URL", DEAD_POSTGRES)
        forget_connections()
        with pytest.raises(calls.CallFailed) as failure:
            calls.send_event(turn.call_id, *last_words)
        assert "went wrong" in failure.value.say
        assert log.human_cases()[0]["visit_id"] == 1  # MongoDB still tells a person
    forget_connections()
    assert calls.send_event(turn.call_id, *last_words).outcome == "confirmed"  # sent again once it is back


def forget_connections():
    db.pool().close()
    db.pool.cache_clear()
    calls.graph.cache_clear()


def test_mongo_down_does_not_stop_a_call_and_nothing_is_lost(fresh, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(config, "MONGO_URL", DEAD_MONGO)
        log.client.cache_clear()
        assert calls.play(10, [("key", "2")]).outcome == "cancelled"
    log.client.cache_clear()
    assert log.mongo().decisions.count_documents({}) == 0
    assert log.flush() > 0 and log.flush() == 0
    assert log.mongo().transcripts.find_one()["outcome"] == "cancelled"
