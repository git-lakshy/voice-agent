"""PostgreSQL: customers, visits, the schedule, calls and responses."""

import atexit
from datetime import date
from functools import lru_cache

from langgraph.checkpoint.postgres import PostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app import config
from app.slots import label


class SlotTaken(Exception):
    """No technician is free in that slot."""


class DoNotCall(Exception):
    """The customer has asked us never to call."""


@lru_cache(maxsize=1)
def pool() -> ConnectionPool:
    connections = ConnectionPool(
        config.DATABASE_URL, min_size=1, max_size=10, timeout=5, open=True,
        check=ConnectionPool.check_connection,
        kwargs={"autocommit": True, "row_factory": dict_row, "connect_timeout": 5},
    )
    atexit.register(connections.close)
    return connections


def query(sql: str, params: tuple = ()) -> list[dict]:
    with pool().connection() as conn:
        cursor = conn.execute(sql, params)
        return cursor.fetchall() if cursor.description else []


OUR_TABLES = {
    "customers", "technicians", "slots", "visits", "schedule", "waiting_list", "calls", "call_responses", "mongo_outbox",
    "checkpoints", "checkpoint_blobs", "checkpoint_writes", "checkpoint_migrations",  # LangGraph's own
}


def reset() -> None:
    """Drop our tables and load the mock data for tomorrow. Refuses a database that holds anything else."""
    tables = {row["tablename"] for row in query("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")}
    if tables - OUR_TABLES:
        raise ValueError(f"DATABASE_URL points to a database with other tables ({', '.join(sorted(tables - OUR_TABLES))}). "
                         "Use an empty one.")
    schema = (config.ROOT / "db/schema.sql").read_text(encoding="utf-8")
    seed = (config.ROOT / "db/seed.sql").read_text(encoding="utf-8")
    with pool().connection() as conn:
        if tables:
            conn.execute(f"DROP TABLE {', '.join(sorted(tables))} CASCADE")
        conn.execute(schema)
        conn.execute(seed.replace("{date}", config.tomorrow().isoformat()))
    PostgresSaver(pool()).setup()  # the tables where LangGraph keeps paused calls


# ---- Calls and responses ----

def open_call(call_id: str, visit_id: int) -> dict:
    """Create the call once. Refuses customers on the do-not-call list."""
    visit = query(
        """SELECT v.id AS visit_id, v.visit_date, v.appliance, v.status, v.customer_id,
                  c.name, c.language, c.do_not_call, s.slot_id
           FROM visits v JOIN customers c ON c.id = v.customer_id
           LEFT JOIN schedule s ON s.visit_id = v.id WHERE v.id = %s""", (visit_id,))
    if not visit:
        raise ValueError(f"There is no visit {visit_id}")
    if visit[0]["do_not_call"]:
        raise DoNotCall(visit[0]["name"])
    query("INSERT INTO calls (id, visit_id) VALUES (%s, %s) ON CONFLICT DO NOTHING", (call_id, visit_id))
    return visit[0]


def call_status(call_id: str) -> str:
    rows = query("SELECT status FROM calls WHERE id = %s", (call_id,))
    if not rows:
        raise ValueError(f"There is no call {call_id}")
    return rows[0]["status"]


def save_response(event_id: str, call_id: str, kind: str, value: str) -> bool:
    """Save the raw event before anything else happens. False = already handled."""
    query("""INSERT INTO call_responses (event_id, call_id, kind, value)
             VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING""", (event_id, call_id, kind, value))
    return not query("SELECT handled FROM call_responses WHERE event_id = %s", (event_id,))[0]["handled"]


def save_meaning(event_id: str, meaning: str) -> None:
    query("UPDATE call_responses SET meaning = %s WHERE event_id = %s", (meaning, event_id))


def mark_handled(event_id: str) -> None:
    query("UPDATE call_responses SET handled = true WHERE event_id = %s", (event_id,))


def stop_calls(visit_id: int) -> None:
    query("""UPDATE customers SET do_not_call = true
             WHERE id = (SELECT customer_id FROM visits WHERE id = %s)""", (visit_id,))


def calls_left(visit_date: date) -> int:
    """Booked visits whose call has not finished yet."""
    return query(
        """SELECT count(*) AS n FROM visits v LEFT JOIN calls c ON c.visit_id = v.id
           WHERE v.visit_date = %s AND v.source = 'booking' AND v.status = 'booked'
             AND coalesce(c.status, 'in_progress') = 'in_progress'""", (visit_date,))[0]["n"]


# ---- The schedule ----

def open_slots(visit_date: date) -> list[int]:
    """Slots where at least one technician is free."""
    rows = query(
        """SELECT DISTINCT s.id FROM slots s CROSS JOIN technicians t
           WHERE NOT EXISTS (SELECT 1 FROM schedule b WHERE b.visit_date = %s
                             AND b.slot_id = s.id AND b.technician_id = t.id)
           ORDER BY s.id""", (visit_date,))
    return [row["id"] for row in rows]


def _take_slot(conn, visit_id: int, visit_date: date, slot_id: int, prefer: int = 0) -> int:
    """Insert a schedule row for a free technician. The primary key decides who wins a race."""
    for _ in range(3):  # one try per technician, in case others book at the same moment
        row = conn.execute(
            """INSERT INTO schedule (visit_date, technician_id, slot_id, visit_id)
               SELECT %(date)s, t.id, %(slot)s, %(visit)s FROM technicians t
               WHERE NOT EXISTS (SELECT 1 FROM schedule b WHERE b.visit_date = %(date)s
                                 AND b.slot_id = %(slot)s AND b.technician_id = t.id)
               ORDER BY t.id = %(prefer)s DESC, t.id LIMIT 1
               ON CONFLICT DO NOTHING RETURNING technician_id""",
            {"date": visit_date, "slot": slot_id, "visit": visit_id, "prefer": prefer}).fetchone()
        if row:
            return row["technician_id"]
    raise SlotTaken(slot_id)


def settle(visit_id: int, status: str, reason: str, slot_id: int | None = None,
           problem: str | None = None, landmark: str | None = None,
           call_id: str | None = None, outcome: str | None = None) -> dict | None:
    """Write one decision in a single transaction: status, slot and end of call.

    If the new slot is taken, everything rolls back and the old slot is kept.
    """
    with pool().connection() as conn, conn.transaction():
        visit = conn.execute("SELECT visit_date FROM visits WHERE id = %s FOR UPDATE", (visit_id,)).fetchone()
        held = conn.execute("SELECT technician_id, slot_id FROM schedule WHERE visit_id = %s", (visit_id,)).fetchone()
        if status == "cancelled":
            conn.execute("DELETE FROM schedule WHERE visit_id = %s", (visit_id,))
        elif slot_id and (held is None or held["slot_id"] != slot_id):
            conn.execute("DELETE FROM schedule WHERE visit_id = %s", (visit_id,))
            _take_slot(conn, visit_id, visit["visit_date"], slot_id, held["technician_id"] if held else 0)
        conn.execute(
            """UPDATE visits SET status = %s, reason = %s, problem = coalesce(%s, problem),
                      landmark = coalesce(%s, landmark), updated_at = now() WHERE id = %s""",
            (status, reason, problem, landmark, visit_id))
        if call_id:
            conn.execute("UPDATE calls SET status = 'completed', outcome = %s, ended_at = now() WHERE id = %s",
                         (outcome or status, call_id))
        return conn.execute(
            """SELECT t.name AS technician, b.slot_id FROM schedule b
               JOIN technicians t ON t.id = b.technician_id WHERE b.visit_id = %s""", (visit_id,)).fetchone()


def fail_call(call_id: str, reason: str) -> None:
    """Something broke: keep the slot, confirm nothing, hand the visit to a person."""
    with pool().connection() as conn, conn.transaction():
        conn.execute("UPDATE calls SET status = 'failed', outcome = 'error', ended_at = now() WHERE id = %s", (call_id,))
        conn.execute("""UPDATE visits SET status = 'needs_human', reason = %s, updated_at = now()
                        WHERE id = (SELECT visit_id FROM calls WHERE id = %s)""", (reason, call_id))


def fill_from_waiting_list(visit_date: date) -> list[dict]:
    """Offer open slots to waiting customers, longest wait first. Safe to run twice."""
    results = []
    with pool().connection() as conn, conn.transaction():
        waiting = conn.execute(
            """SELECT w.*, c.name, c.do_not_call FROM waiting_list w JOIN customers c ON c.id = w.customer_id
               WHERE w.visit_id IS NULL ORDER BY w.joined_at FOR UPDATE OF w""").fetchall()
        for person in waiting:
            result = {"waiting_id": person["id"], "customer": person["name"], "visit_id": None}
            if person["do_not_call"]:
                results.append({**result, "reason": "Asked not to be contacted, so not offered a slot"})
                continue
            for slot_id in person["slot_ids"]:
                reason = f"Next on the waiting list who can make {label(slot_id)}, which was open"
                try:
                    with conn.transaction():  # a savepoint: a full slot undoes only this attempt
                        visit_id = conn.execute(
                            """INSERT INTO visits (customer_id, visit_date, appliance, status, source, problem, reason)
                               VALUES (%s, %s, %s, 'confirmed', 'waiting_list', %s, %s) RETURNING id""",
                            (person["customer_id"], visit_date, person["appliance"], person["problem"], reason),
                        ).fetchone()["id"]
                        _take_slot(conn, visit_id, visit_date, slot_id)
                        conn.execute("UPDATE waiting_list SET visit_id = %s WHERE id = %s", (visit_id, person["id"]))
                    results.append({**result, "visit_id": visit_id, "slot_id": slot_id, "reason": reason})
                    break
                except SlotTaken:
                    continue
            else:
                times = " or ".join(label(s) for s in person["slot_ids"])
                results.append({**result, "reason": f"Still waiting: no technician is free at {times}"})
    return results


def schedule(visit_date: date) -> list[dict]:
    """Every technician slot tomorrow, open ones included."""
    return query(
        """SELECT t.name AS technician, s.id AS slot_id, v.id AS visit_id, c.name AS customer,
                  v.appliance, v.status, v.source, v.reason
           FROM technicians t CROSS JOIN slots s
           LEFT JOIN schedule b ON b.technician_id = t.id AND b.slot_id = s.id AND b.visit_date = %s
           LEFT JOIN visits v ON v.id = b.visit_id LEFT JOIN customers c ON c.id = v.customer_id
           ORDER BY t.id, s.id""", (visit_date,))
