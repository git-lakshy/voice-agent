"""Command line. Run "python -m app --help"."""

import argparse
import json
import logging
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import psycopg
from langchain_core.tracers.langchain import wait_for_all_tracers
from pymongo.errors import PyMongoError

from app import calls, cases, config, db, llm, log, safety
from app.agents import decision
from app.slots import label, read_time

OFFLINE_NOTE = "MODEL=offline: a rule-based stand-in is reading the replies. This is not an AI model run."


def show(who: str, text: str) -> None:
    print(f"  {'Agent' if who == 'agent' else 'Customer':9}| {text}")


def load_mock_data() -> None:
    db.reset()
    log.reset()


def print_schedule() -> None:
    print(f"\nSchedule for {config.tomorrow():%A, %d %B %Y}")
    for row in db.schedule(config.tomorrow()):
        who = f"visit {row['visit_id']}, {row['customer']}, {row['appliance']}, {row['status']}" if row["visit_id"] else "open"
        print(f"  {row['technician']:7} {label(row['slot_id']):13} {who}")
        if row["reason"]:
            print(f"  {'':21} why: {row['reason']}")


def print_human_cases() -> None:
    print("\nCases waiting for a person")
    for case in log.human_cases():
        print(f"  {'URGENT ' if case['priority'] else ''}visit {case['visit_id']}: {case.get('question') or case['reason']}")


def play_case(number: int) -> tuple[list[tuple[str, str]], list[str]]:
    """Play one scripted call. Returns the transcript and any differences from what is expected."""
    lines = []

    def record(who: str, text: str) -> None:
        lines.append((who, text))
        show(who, text)

    print(f"\nCase {number}: {cases.CASES[number]['title']}")
    try:
        calls.play(number, cases.CASES[number]["replies"], record)
    except calls.CallFailed as failure:
        record("agent", failure.say)
        print(f"  Failed safely: {failure}")
    problems = cases.check(number)
    result = cases.actual(number)
    print(f"  Result   | {'PASS' if not problems else 'FAIL'}: {result['status']}. {result['reason']}")
    for problem in problems:
        print(f"           | {problem}")
    return lines, problems


# ---- Commands ----

def reset(_args) -> None:
    load_mock_data()
    print(f"Mock data loaded for {config.tomorrow()}.")


def check(_args) -> None:
    """Test each connection and say what to fix."""
    def test(name: str, action, hint: str) -> None:
        try:
            print(f"  OK    {name}: {action()}")
        except Exception as error:
            print(f"  FAIL  {name}: {type(error).__name__}: {str(error)[:160]}\n        {hint}")

    test("PostgreSQL", lambda: db.query("SHOW server_version")[0]["server_version"], "Is it running? Check DATABASE_URL in .env.")
    test("MongoDB", lambda: log.client().server_info()["version"], "Is it running? Check MONGO_URL in .env.")
    test(f"Model ({config.MODEL})", lambda: llm.read_reply("haan, visit confirm karo", "Confirm the visit?").model_dump_json(),
         "Check MODEL and its API key in .env.")
    if config.MODEL.startswith("offline"):
        print(f"        {OFFLINE_NOTE}")


def case(args) -> None:
    if args.break_model:
        config.MODEL = "offline-broken" if config.MODEL == "offline" else config.MODEL + "-does-not-exist"
        print(f"Breaking the model on purpose: MODEL={config.MODEL}")
    load_mock_data()
    play_case(args.number)
    print_human_cases()


def day(_args) -> None:
    """All 10 calls, the waiting list and the final schedule. Writes results/."""
    load_mock_data()
    played = {number: play_case(number) for number in cases.CASES}
    decision.fill_schedule(config.tomorrow().isoformat())  # already done by the last call unless that call failed
    print_schedule()
    print_human_cases()
    passed = sum(not problems for _, problems in played.values())
    print(f"\n{passed} of {len(played)} calls ended as expected.")
    print(f"Saved to {write_results(played)}")


def write_results(played: dict) -> str:
    offline = config.MODEL.startswith("offline")
    now = datetime.now(ZoneInfo(config.TIME_ZONE))
    text = [f"# Results for the 8 test cases ({'offline run' if offline else 'live model run'})\n",
            OFFLINE_NOTE if offline else f"Model: `{config.MODEL}`.",
            f"Produced by `python -m app day` on {now:%d %B %Y, %I:%M %p} India time.\n",
            "| Case | Customer behaviour | Replies saved as | Result | Reason saved | Check |", "|---|---|---|---|---|---|"]
    for number, (_, problems) in played.items():
        result = cases.actual(number)
        also = "; question sent to a person" if result["question_to_human"] else ""
        also += "; marked do not call" if result["do_not_call"] else ""
        replies = ", ".join(meaning or "not read" for meaning in result["meanings"])
        text.append(f"| {number} | {cases.CASES[number]['title']} | {replies} | {result['status']}{also} | {result['reason']} | "
                    f"{'PASS' if not problems else 'FAIL: ' + '; '.join(problems)} |")
    text.append("\n## Transcripts")
    for number, (lines, _) in played.items():
        text.append(f"\n### Case {number}: {cases.CASES[number]['title']}\n")
        text += [f"- **{who.title()}:** {words}" for who, words in lines]
    text += ["\n## Final schedule\n", "| Technician | Time | Visit | Status | Reason |", "|---|---|---|---|---|"]
    for row in db.schedule(config.tomorrow()):
        visit = f"{row['visit_id']}: {row['customer']}, {row['appliance']}" if row["visit_id"] else "open"
        text.append(f"| {row['technician']} | {label(row['slot_id'])} | {visit} | {row['status'] or ''} | {row['reason'] or ''} |")
    text += ["\n## Waiting list\n", "| Customer | Decision | Reason |", "|---|---|---|"]
    for item in log.mongo().decisions.find({"_id": {"$regex": ":waiting:"}}).sort("_id", 1):
        text.append(f"| {item['customer']} | {item['decision']} | {item['reason']} |")
    text += ["\n## Cases sent to a human (MongoDB)\n", "```json",
             json.dumps(log.human_cases(), indent=2, ensure_ascii=False, default=str), "```"]
    path = config.ROOT / "results" / f"test_cases_{'offline' if offline else 'live'}.md"
    path.write_text("\n".join(text) + "\n", encoding="utf-8")
    return str(path.relative_to(config.ROOT))


def chat(args) -> None:
    """Be the customer yourself."""
    print("Type 1, 2 or 3 as a key press, or a sentence. Press Enter alone for no answer, or type bye to hang up.")
    try:
        turn = calls.start_call(args.visit)
        while True:
            show("agent", turn.say or "[the call has ended]")
            if turn.done:
                break
            words = input("  You      | ").strip()
            kind = "no_answer" if not words else "hang_up" if words.lower() == "bye" else \
                "key" if len(words) == 1 and words in "0123456789*#" else "text"
            turn = calls.send_event(turn.call_id, kind, "" if kind in ("no_answer", "hang_up") else words)
        print(f"  Result   | {turn.outcome}")
    except calls.CallFailed as failure:
        show("agent", failure.say)
        print(f"  Failed safely: {failure}")
    except db.DoNotCall as name:
        print(f"  Not calling {name}: they asked us not to.")


def schedule(_args) -> None:
    print_schedule()


def humans(_args) -> None:
    print_human_cases()


def resolve(args) -> None:
    print(decision.resolve(args.visit, args.choice))


def fill(_args) -> None:
    """The cut-off: fill open slots even if some calls never finished."""
    for item in decision.fill_schedule(config.tomorrow().isoformat()):
        print(f"  {item['customer']}: {item['reason']}")


def sync(_args) -> None:
    print(f"{log.flush()} documents sent to MongoDB.")


def evaluate(_args) -> None:
    """Read the 10 training samples with the current model and compare the fields that drive decisions."""
    right, rows = 0, (config.ROOT / "data/training_samples.jsonl").read_text(encoding="utf-8").splitlines()
    for number, row in enumerate(rows, 1):
        messages = json.loads(row)["messages"]
        wanted = json.loads(messages[2]["content"])
        if flags := safety.flags(messages[1]["content"]):  # as in a call, the rules go first and no model is asked
            got = {**wanted, "intent": flags[0]}
        else:
            got = llm.read_reply(messages[1]["content"], "").model_dump()
        wrong = [f for f in ("appliance_problem", "address_landmark", "question") if bool(wanted[f]) != bool(got[f])]
        wrong += ["intent"] if wanted["intent"] != got["intent"] else []
        wrong += ["time"] if read_time(wanted["preferred_time"]) != read_time(got["preferred_time"]) else []
        right += not wrong
        print(f"  {number:2} {'OK  ' if not wrong else 'DIFF'} {messages[1]['content']}" + (f"\n       differs on: {', '.join(wrong)}" if wrong else ""))
    print(f"{right} of {len(rows)} samples match ({config.MODEL}).")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # Hindi text on a Windows terminal
    logging.basicConfig(level=logging.WARNING, format="  %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(prog="python -m app", description="Repair visit voice agent (text simulation)")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, function, text in [
        ("check", check, "test the databases and the model"),
        ("reset", reset, "load fresh mock data for tomorrow"),
        ("day", day, "all 10 calls, the final schedule and the results file"),
        ("case", case, "one test case (1 to 10) on fresh data"),
        ("chat", chat, "be the customer for one visit (1 to 10)"),
        ("schedule", schedule, "tomorrow's schedule by technician"),
        ("humans", humans, "cases waiting for a person"),
        ("resolve", resolve, "settle a case as the person in charge"),
        ("fill", fill, "give open slots to the waiting list now"),
        ("sync", sync, "send documents that waited while MongoDB was down"),
        ("evaluate", evaluate, "compare the model with the 10 training samples"),
    ]:
        command = commands.add_parser(name, help=text)
        command.set_defaults(run=function)
        if name == "case":
            command.add_argument("number", type=int, choices=list(cases.CASES))
            command.add_argument("--break-model", action="store_true", help="make the model call fail on purpose")
        if name in ("chat", "resolve"):
            command.add_argument("visit", type=int)
        if name == "resolve":
            command.add_argument("choice", choices=["confirm", "cancel"])
    args = parser.parse_args()
    if config.MODEL.startswith("offline") and args.command in ("day", "case", "chat", "evaluate"):
        print(OFFLINE_NOTE)
    try:
        args.run(args)
    except ValueError as error:
        sys.exit(f"  {error}")
    except psycopg.OperationalError:
        sys.exit("  PostgreSQL is not reachable. Start it, then run: python -m app check")
    except PyMongoError:
        sys.exit("  MongoDB is not reachable. Start it, then run: python -m app check")
    finally:
        wait_for_all_tracers()


if __name__ == "__main__":
    main()
