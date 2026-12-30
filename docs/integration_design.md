# Integration design: plugging into an existing booking platform

The booking platform stays the owner of customers, technicians and visits. The voice agent owns calls, replies and decisions.
Built in this project: the agents, both databases, repeated-event handling, crash recovery and the MongoDB outbox. Design only: the HTTP API, queues, signatures and platform sync.

![How the voice agent connects to the booking platform](integration.png)

**APIs**

| Direction | Call | Purpose |
|---|---|---|
| Platform to agent | `POST /call-batches` `{date, visit_ids}` | Start tomorrow's confirmations. The same date and visit never creates a second call |
| Phone provider to agent | `POST /telephony/events` `{event_id, call_id, kind, value}` | Each key press, sentence, no answer or hang-up |
| Agent to platform | `POST /slots/hold`, `PATCH /visits/{id}` | Move, confirm or cancel. The platform replies 409 if the slot is taken |
| Team to agent | `POST /cases/{id}/resolve` | A person confirms or cancels a handed-over visit |

**Webhooks the agent sends:** `visit.confirmed`, `visit.rescheduled`, `visit.cancelled`, `visit.needs_human`, `schedule.ready`.
Every webhook, in or out, carries a signature (HMAC), a timestamp and an `event_id`. The receiver checks the signature, saves the event, replies 200 at once and does the work from the queue.

**Tables**

| Table | Owner | Link |
|---|---|---|
| `customers`, `technicians`, `slots`, `visits`, `waiting_list` | Platform. The agent keeps a copy | `external_id` and `version`, so an old update never overwrites a newer one |
| `schedule` | Platform in production, agent in this project | `PRIMARY KEY (visit_date, technician_id, slot_id)` stops double booking in either place |
| `calls`, `call_responses` | Agent | `event_id` is the primary key, so a repeated event is one row |
| `transcripts`, `extractions`, `decisions` (MongoDB) | Agent | `visit_id` and `call_id` |

**When something fails**

| Failure | What happens |
|---|---|
| Webhook delivered twice or late | Same `event_id` is handled once. Events after the call ended change nothing |
| Phone provider down | The call stays in the queue and is retried with growing gaps. At the cut-off time the visit goes to a person |
| Model slow, down or returns bad JSON | Retried, then the case goes to a person. Keys 1, 2, 3, danger and opt-out never need the model |
| PostgreSQL down | Nothing is announced as booked. The customer hears an apology and the case is noted in MongoDB |
| MongoDB down | The call goes on. Logs wait in the PostgreSQL `mongo_outbox` table and are sent later |
| Platform API down or replies 409 | Down: the change waits in an outbox and is retried with the same key. 409: the agent offers another slot |
| Worker crashes during a call | LangGraph state is in PostgreSQL, so another worker continues from the last step |

**Privacy:** call only within allowed hours, check `do_not_call` before every call, say it is an automated call, keep phone numbers out of model prompts and traces, and delete transcripts after a set period.
