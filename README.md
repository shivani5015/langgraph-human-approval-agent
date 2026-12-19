# Sampann Bank — Banking AI Assistant

A banking system where every money operation requires **human approval** before it executes, built with FastAPI, LangGraph, Gemini and MySQL.

It also accepts **webhook events** from external systems and runs the same approval workflow automatically — with FIFO ordering, idempotency, retries and dead letter handling.

---

## Features

**Banking** — create account, close account (soft delete), credit, debit

**Human-in-the-loop approval**
- The workflow pauses at the approval step and resumes only after a decision
- A requester cannot approve their own request
- An approved transaction executes exactly once
- A rejected transaction leaves the balance untouched
- Debit can never make a balance negative

**AI chatbot** — answers bank policy questions strictly from the bank's own information, never invents a policy

**Retrieval (RAG)** — only the relevant section of the policy is sent to the model, not the whole document

**Event automation** — webhook intake, FIFO processing, idempotency, retry, dead letter

**Reliability** — keyword fallback classifier when the LLM is unavailable

---

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI |
| Workflow | LangGraph — StateGraph, conditional edges, interrupt, checkpointer |
| LLM | Google Gemini (`gemini-3.5-flash-lite`) |
| Retrieval | scikit-learn — TF-IDF vectors, cosine similarity |
| Database | MySQL with SQLAlchemy ORM |
| Frontend | HTML, CSS, JavaScript (single page) |
| Background work | Python threading |

---

## Project structure

```
banking_system/
├── app/
│   ├── core/          config.py, logger.py
│   ├── db/            session.py, models.py
│   ├── services/      bank_info.py, gemini_services.py, rag_service.py,
│   │                  bank_service.py, event_service.py
│   ├── graph/         banking_graph.py
│   ├── api/           routes.py
│   └── worker.py      background event processor
├── frontend/          index.html
├── logs/              daily log files
├── main.py
├── test_all.py        banking tests
├── test_events.py     event automation tests
├── evaluate_data.py   intent classifier evaluation
└── eval_data.py       labelled query set
```

---

## Database

| Table | Holds |
|---|---|
| users | id, name, email, password |
| accounts | account_number, balance, `is_active` |
| transactions | type, amount, status, `requested_by`, `approved_by`, `thread_id` |
| events | `event_id` (unique), payload, status, tries, error |

- `is_active` enables soft delete, so closing an account never breaks its transaction history
- `requested_by` + `approved_by` enforce that a requester cannot approve their own request
- `thread_id` links a paused workflow to its request, which is how it resumes after approval
- `event_id` is unique — the idempotency guarantee at database level
- The events table carries no foreign keys: events arrive from outside and may be invalid, so they are stored first and validated during processing

---

## Workflow

```
START → find_intent
         ├─ create_account → create_node        → END
         ├─ delete_account → delete_node        → END
         ├─ credit / debit → save_request_node
         │                        ↓
         │                   human_approval  ⏸ paused
         │                        ├─ approved_node → END
         │                        └─ rejected_node → END
         └─ anything else  → answer_node        → END
```

1. `save_request_node` writes the request to MySQL as `pending`. No money moves.
2. `human_approval` calls `interrupt()`. The graph stops and its state is saved under a thread id.
3. `/decide` sends `Command(resume=...)` for that thread id.
4. The graph continues from where it stopped and only then updates the balance.

Saving and pausing are separate nodes on purpose: on resume the node containing `interrupt()` runs again from the top, so combining them would save the request twice.

---

## Event automation

```
POST /webhook → events table (duplicate event_id rejected) → respond immediately
                        ↓
background worker, every 2 seconds → oldest pending event first (FIFO)
                        ↓
run the workflow → success: done
                 → failure: tries + 1, stays pending, retried next cycle
                            after 2 tries → status dead
```

A failed event simply stays `pending`, so the worker's next cycle retries it — no separate retry code path. Events created through a webhook still require human approval.

---

## Retrieval

The bank policy is split into sections, vectorised with TF-IDF, and the sections closest to the question are retrieved by cosine similarity. Only those are placed in the prompt.

| | Characters sent to the model |
|---|---|
| Whole policy in every prompt | 745 |
| Retrieved sections only | 151 – 190 |
| **Reduction** | **75 – 80%** |

`test_all.py` answers the same question both ways and logs both context sizes. The answers come back identical, so the smaller context costs nothing in quality.

Retrieval is not always perfect — a question about a topic the policy does not cover still returns a weak match. The answer stays correct anyway, because the prompt restricts the model to the information it is given. Retrieval narrows the context; the grounding instruction is a second layer that keeps an imperfect retrieval from becoming a wrong answer.

A minimum similarity score filters out weak matches. When nothing clears it, the model is not called at all and the user gets the helpline response directly.

---

## Evaluation

The intent classifier is measured against a labelled query set (`eval_data.py`) covering all eight intents.

```bash
python evaluate_data.py
```

Reports overall accuracy, per-intent accuracy, and which intents were confused with which. Results are saved to `eval_results.csv`.

**Current result:** 9/10 correct — the one failure was a genuinely ambiguous query sitting between `complaint` and `account_info`.

---

## Fallback

If the LLM call fails — quota, outage, bad key — `understand_query()` falls back to a keyword classifier instead of raising. The system degrades in quality rather than going down.

Every response carries a `source` field (`gemini` or `fallback`) so evaluation never mistakes a fallback answer for an LLM answer.

---

## API

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/create-account` | open a new account |
| POST | `/close-account` | close an account |
| POST | `/transaction` | request a credit or debit |
| GET | `/pending` | list requests awaiting approval |
| POST | `/decide` | approve or reject a request |
| POST | `/chat` | ask the chatbot |
| POST | `/webhook` | receive an event from an external system |
| GET | `/events` | list recent events |
| GET | `/dead-letter` | list permanently failed events |

---

## Setup

```bash
uv sync
```

`.env`:

```
DATABASE_URL=mysql+pymysql://root:password@localhost/banking_system
GEMINI_API_KEY=your_key_here
```

```sql
CREATE DATABASE banking_system;
```

```bash
uvicorn main:app --reload
```

App at `http://127.0.0.1:8000`, API docs at `/docs`. Tables are created automatically on startup.

---

## Testing

```bash
python test_all.py        # banking + chatbot — 21 checks, no server needed
python test_events.py     # event automation — server must be running
python evaluate_data.py   # intent classifier accuracy
```

---

## Design notes

- **Gemini never touches money.** It identifies intent and answers policy questions; all balance changes happen in deterministic Python inside `bank_service.py`.
- **Form submissions pass their intent directly**, so the LLM is called only where natural language actually needs interpreting.
- **Two layers of grounding.** Retrieval narrows what the model sees, and the prompt restricts it to that content.
- **Error handling is centralised** in one exception handler rather than repeated in every endpoint.
- **Every important event is logged** with the user or admin who caused it.

---

## Limitations

This is an educational project, not a production banking application.

- No authentication — user and admin ids are fixed for the demo
- Passwords are stored as plain text
- `MemorySaver` keeps workflow state in memory, so a restart clears paused workflows
- No webhook signature verification
- Retrieval uses TF-IDF, which matches on words rather than meaning; a larger policy would call for sentence embeddings and a vector index
- A single worker; running several would need row locking to avoid picking the same event twice