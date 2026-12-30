# Repair visit voice agent

Calls each customer the day before a home appliance repair, confirms the visit, collects the details and builds tomorrow's technician schedule. It works in English, Hindi and Hinglish.

Calls are simulated in text, which the assignment allows. All data is mock data.

- Results for the 8 test cases: [with Gemini](results/test_cases_live.md) and [offline](results/test_cases_offline.md)
- [Database queries with their output](results/database_queries.md)
- [Flow diagram](docs/flow_diagram.md)
- [Integration design, one page](docs/integration_design.pdf)
- [10 training samples](data/training_samples.jsonl)

## Flow of one call

```mermaid
flowchart TD
    START([Call starts]) --> calling_agent
    calling_agent["<b>1. Calling agent</b><br/>greets, offers 1, 2 or 3"]
    listen[/"listen<br/>pauses until the customer replies"/]
    understand["understand<br/>key table, safety rules, then the model"]
    answer_question["answer_question<br/>FAQ and price list"]
    detail_agent["<b>2. Detail agent</b><br/>problem, landmark, time"]
    decision_agent["<b>3. Decision agent</b><br/>books, moves, cancels"]
    human_handoff["human_handoff<br/>urgent cases first"]
    build_schedule["build_schedule<br/>fills open slots from the waiting list"]
    DONE([Call ends])

    calling_agent -.-> listen
    calling_agent -.->|chose 1 or 3| detail_agent
    calling_agent -.->|settled| decision_agent
    listen --> understand
    understand -.->|menu reply| calling_agent
    understand -.->|details| detail_agent
    understand -.->|question| answer_question
    understand -.->|danger or do not call| decision_agent
    answer_question -.-> calling_agent
    answer_question -.-> detail_agent
    detail_agent -.->|something missing| listen
    detail_agent -.->|ready| decision_agent
    decision_agent -.->|slot just taken| listen
    decision_agent -.->|unclear or urgent| human_handoff
    decision_agent -.->|last call| build_schedule
    decision_agent -.-> DONE
    human_handoff -.->|last call| build_schedule
    human_handoff -.-> DONE
    build_schedule --> DONE

    classDef agent fill:#cfe2ff,stroke:#1f5fbf,color:#0b2545
    classDef person fill:#ffe0cc,stroke:#c2500a,color:#4a1d00
    class calling_agent,detail_agent,decision_agent agent
    class human_handoff person
```

Dashed arrows are conditional routes. A larger picture is in [docs/flow_diagram.md](docs/flow_diagram.md).

## How it works

| Agent | Job | Code |
|---|---|---|
| 1. Calling | "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule." Handles wrong keys, no answer and a change of mind | `app/agents/calling.py` |
| 2. Detail | Gets the problem, a landmark and a time as JSON, and asks only for what is missing | `app/agents/detail.py` |
| 3. Decision | Books, moves or cancels, fills open slots from the waiting list, hands unclear or urgent cases to a person, and saves a one-line reason each time | `app/agents/decision.py` |

`app/graph.py` joins them as one LangGraph graph. One run is one phone call.

**The main idea: the model reads language, and code makes decisions.** The model turns a sentence into JSON and words the answers to FAQ questions. It cannot book, cancel or clear a warning.

- **Danger and "do not call me"** are matched by fixed rules before any model call. The model can add a warning but never remove one.
- **Time:** the model only quotes the customer's words. `app/slots.py` turns "2 se 4 baje" into a slot, and turns "after lunch, maybe" into a question.
- **Questions:** the answer must come from `knowledge/`. Code checks that it names a passage it was given and that every number in it is in that passage. If not, the agent says it does not know and a person gets the question.
- **Failures:** any error ends in one place, `app/calls.py`. Nothing is confirmed, the slot stays held, the customer hears an apology and a person gets the case.

### One reply, step by step

```mermaid
sequenceDiagram
    participant C as Customer
    participant G as LangGraph
    participant M as Model
    participant P as PostgreSQL
    participant D as MongoDB
    C->>G: "4 to 6 PM please, near Lake Park"
    G->>P: save the reply
    G->>G: check danger and do-not-call rules
    G->>M: what does this reply say?
    M-->>G: JSON
    G->>D: save the words and the JSON
    G->>G: turn "4 to 6 PM" into a slot
    G->>P: book the slot
    alt slot is free
        P-->>G: booked
        G->>D: save the decision and its reason
        G-->>C: confirmed, with the technician's name
    else slot was just taken
        P-->>G: refused by the primary key
        G-->>C: offers the open times
    end
```

### What the 10 calls look like

```mermaid
pie showData title How the 10 calls ended
    "Confirmed at the booked time" : 3
    "Moved to another time" : 2
    "Sent to a person" : 4
    "Cancelled" : 1
```

```mermaid
pie showData title What read each of the 25 customer events
    "Model" : 12
    "Key press or no answer" : 11
    "Safety rule" : 2
```

## Setup

You need Python 3.11 or newer and Docker.

```
python -m venv .venv
```

Activate it with `.venv\Scripts\activate` on Windows or `source .venv/bin/activate` on Mac and Linux (`activate.fish` in the fish shell). Then:

```
pip install -r requirements.txt
docker compose up -d
```

The databases need about 10 seconds to start the first time.

Copy `.env.example` to `.env`. It works as it is, in offline mode. Then:

```
python -m app check
python -m app day
```

`check` tests both databases and the model. `day` plays all 10 calls, prints tomorrow's schedule and writes `results/`.

### Offline mode and a real model

`MODEL=offline` uses a small set of rules instead of a model, so the project and its tests run without a key. **It is not AI**, and every offline run says so.

For a real model, set `MODEL` and that provider's key in `.env`, for example `MODEL=google_genai:gemini-3.5-flash-lite` with `GOOGLE_API_KEY`. `MODEL_RPM` keeps calls under a free plan's limit per minute.

For traces, set `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY`. Each call played by `day` or `case` is one trace named `repair_call`.

## Commands

| Command | What it does |
|---|---|
| `python -m app day` | All 10 calls, the schedule and the results file |
| `python -m app case 6` | One test case on fresh data. Add `--break-model` to make the model fail on purpose |
| `python -m app chat 5` | Be the customer yourself for visit 5 |
| `python -m app schedule` | Tomorrow's schedule by technician |
| `python -m app humans` | Cases waiting for a person |
| `python -m app resolve 8 cancel` | Settle a case as the person in charge |
| `python -m app evaluate` | Compare the current model with the 10 training samples |
| `python -m app reset`, `fill`, `sync` | Reload mock data, fill open slots now, resend logs kept while MongoDB was down |
| `python -m pytest` | All tests. They reload the mock data |

## Databases

**PostgreSQL holds facts that must be right and must agree with each other.** Moving a visit changes its slot, its status and the call in one transaction, so all of it happens or none of it does.

| Table | Why it is here |
|---|---|
| `customers`, `technicians`, `slots`, `visits` | Linked by foreign keys. A visit cannot point to a customer who does not exist |
| `schedule` | The primary key stops double booking |
| `waiting_list` | Filling a slot and marking the person as placed must happen together |
| `calls`, `call_responses` | Fixed columns, counted and joined to visits. The event id is the primary key, so a repeat is stored once |

**MongoDB holds records whose shape varies and that are read as a whole.**

| Collection | Why it is here |
|---|---|
| `transcripts` | One call is one document, with as many turns as the call had |
| `extractions` | The customer's words next to the JSON taken from them. The fields can change without a migration |
| `decisions` | Each kind of decision keeps different details. Losing one must not stop a call |

```mermaid
erDiagram
    customers ||--o{ visits : books
    customers ||--o{ waiting_list : "waits in"
    visits ||--o| schedule : "holds one slot"
    technicians ||--o{ schedule : works
    slots ||--o{ schedule : "is taken in"
    visits ||--o| calls : "gets one call"
    calls ||--o{ call_responses : records
    visits |o--o| waiting_list : "placed as"
    customers {
        int id PK
        text name
        text language
        boolean do_not_call
    }
    visits {
        int id PK
        int customer_id FK
        date visit_date
        text status
        text reason
    }
    schedule {
        date visit_date PK
        int technician_id PK, FK
        int slot_id PK, FK
        int visit_id UK, FK
    }
    technicians {
        int id PK
        text name
    }
    slots {
        int id PK
        time starts
        time ends
    }
    waiting_list {
        int id PK
        int customer_id FK
        int[] slot_ids
        int visit_id FK
    }
    calls {
        text id PK
        int visit_id UK, FK
        text status
        text outcome
    }
    call_responses {
        text event_id PK
        text call_id FK
        text kind
        text meaning
    }
```

Schema: [`db/schema.sql`](db/schema.sql). To run the required queries:

```
docker compose exec postgres psql -U agent -d repair -P pager=off -f /db/queries.sql
docker compose exec mongo mongosh repair /db/queries_mongo.js
```

### The same slot cannot be booked twice

```sql
PRIMARY KEY (visit_date, technician_id, slot_id)
```

One row in `schedule` means the slot is taken, so PostgreSQL itself refuses a second one, whatever the code does. `visit_id` is also unique, so one visit cannot hold two slots. If two customers ask at the same moment, one insert wins and the other customer is offered another time and keeps the old slot until then. `tests/test_failures.py` races nine customers for two places.

## Choices I made

- **No answer:** the agent calls twice, then a person takes over. The slot stays held.
- **"I will not be home" after pressing 1:** nothing is confirmed until the end of the call, so there is nothing to undo. The agent offers cancel or reschedule.
- **A vague or full time:** the agent offers real open slots once. If the time is still unclear, a person takes over.
- **Unknown question:** a person gets the question, and the call goes on, because the visit can still be confirmed.
- **"Do not call me again":** this is saved at once and stops every later call. The visit goes to a person who is told not to phone.
- **Cancel in words is checked once.** Key 2 is certain, but speech can be misheard, and a cancelled slot goes to someone else.
- **Waiting list:** it is filled after the last call, so booked customers choose first. The longest wait goes first. Everyone on the list has already agreed to the times saved with their name.
- **A held slot is not a confirmed visit.** Technicians should go only to visits marked `confirmed`.

## Moving to real phone calls

This part is a plan and is not built. Speech goes around the same graph, and the graph does not change:

```mermaid
flowchart LR
    phone(["Customer's phone"]) <--> provider[Phone provider]
    provider -->|audio| stt[Speech to text]
    stt -->|text| graph1["send_event()<br/>LangGraph"]
    provider -->|key presses| graph1
    graph1 -->|text| tts[Text to speech]
    tts -->|audio| provider
```

- **Text stays in the middle.** The safety rules, transcripts and saved JSON all need the words. A single speech-to-speech model would hide them.
- **Most lines can be recorded once.** The agent speaks fixed texts from `app/messages.py`, so their audio can be cached. Speech is often the largest cost of a call.
- **Stop talking on words, not noise.** The agent should pause only when speech to text returns real words, so a cough does not cut it off.
- **Watch the slowest replies.** Measure the 95th percentile per step, because one long silence is what makes a caller hang up.
- **A call ends once.** A hang-up and a timeout can arrive together. `app/calls.py` already locks each call and ignores events after it has ended.

These points draw on [this article about production voice pipelines](https://dev.to/bhoomi_agrawal_d99bf7a78e/why-production-voice-ai-runs-a-cascaded-pipeline-and-how-we-cut-our-voice-costs-by-over-88-3i4p).

## Limits

- No real phone calls or speech recognition. A phone provider would call the same two functions as the simulator, `start_call()` and `send_event()`.
- The danger and opt-out rules lean towards caution. "Please don't call before 10" counts as an opt-out, and a person sorts it out.
- The built-in search matches spelling, not meaning. Set `EMBEDDING_MODEL` to use a provider's embeddings.
- The agent offers tomorrow only. Any other day goes to a person.
- The waiting list goes strictly in order. It does not search for the combination that would place the most people.
