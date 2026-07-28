# AI Book Finder — Async LLM Job Platform

A production-style backend that runs LLM-powered book recommendations as
**asynchronous background jobs**, with built-in **evaluation metrics**
(latency, token usage, cost) recorded for every request.

Built as the foundation for a general AI workflow platform: the same
queue → worker → database loop dispatches multiple **job types** (a direct
LLM call, or RAG retrieval) and could extend to any AI task.

## Architecture
```
Client → POST /jobs → PostgreSQL (PENDING) → Redis queue → Celery worker

Worker dispatches by job_type:
  simple → Groq LLM
  rag    → query → OpenAI embedding → pgvector retrieval (cosine)
                 → context prompt → Groq generation

Worker → PostgreSQL (SUCCESS/FAILED + result + eval metrics)

Client → GET /jobs/{id} → status, result, latency, tokens, cost
```



The RAG book corpus is embedded **offline** (`seed_books.py`) into pgvector;
at query time the nearest books are retrieved and passed to the LLM as context.

## Features

- **Async job processing** — `POST /jobs` returns immediately with a
  `job_id`; the LLM work runs in a background Celery worker, so slow model
  calls never block the API.
- **Multiple job types** — `simple` (direct LLM recommendation) and `rag`
  (semantic retrieval over a book corpus, then generation), dispatched by a
  `job_type` field.
- **RAG with pgvector** — book descriptions are embedded with OpenAI
  `text-embedding-3-small` and stored in Postgres. At query time the user's
  query is embedded and the nearest books are retrieved via cosine distance
  (`<=>`), then passed to the LLM as grounding context.
- **Evaluation metrics per job** — every job records `latency_ms`,
  `input_tokens`, `output_tokens`, `estimated_cost`, and `error_type`,
  making the platform observable and cost-aware.
- **Pluggable LLM providers** — a `Protocol`-based abstraction lets you swap
  providers (Groq for generation, or a fake provider for offline testing)
  without changing the calling code.
- **Interactive API docs** — FastAPI's auto-generated Swagger UI at `/docs`.
- **Agentic job type** — multi-step orchestration: retrieve → generate →
  grounding check → retry. Records `retry_count` per job.

## Tech Stack

| Layer            | Choice                                   |
|------------------|------------------------------------------|
| API              | FastAPI (async)                          |
| Task queue       | Celery + Redis                           |
| Database         | PostgreSQL + pgvector                    |
| ORM              | SQLModel (async SQLAlchemy)              |
| LLM (generation) | Groq (`llama-3.3-70b-versatile`)         |
| Embeddings       | OpenAI (`text-embedding-3-small`, 1536d) |

## Running Locally

```
bash
# 1. Start Redis (Docker) and PostgreSQL, then enable pgvector:
psql -U postgres -d ai_book_finder -c "CREATE EXTENSION IF NOT EXISTS vector;"

# 2. Install dependencies
uv pip install -r requirements.txt

# 3. Configure environment (create a .env file)
#    GROQ_API_KEY=...
#    OPENAI_API_KEY=...
#    DATABASE_URL=postgresql+asyncpg://...

# 4. Seed the book corpus (creates the books table + embeddings)
python seed_books.py

# 5. Start the worker and API in separate terminals
uv run celery -A celery_app worker -l info
uv run uvicorn app:app --reload

# 6. Open the interactive docs and submit a job
open http://localhost:8000/docs
```

Example request:

​```json
POST /jobs
{ "query": "I want a suspenseful murder mystery", "job_type": "rag" }
​```

## Technical Notes

**Bridging async DB access inside a synchronous Celery task.**
Celery tasks run synchronously, but the app uses an async database engine.
An initial implementation called `asyncio.run()` inside the task, which
spins up a fresh event loop on every call. This conflicted with the async
engine's connection pool — connections bound to a previous (now-destroyed)
loop raised `Future attached to a different loop`.

The fix uses `asgiref.async_to_sync`, which reuses a persistent loop rather
than creating a new one per task. Cleaner long-term options would be a
synchronous DB driver in the worker, or migrating to
[arq](https://github.com/samuelcolvin/arq) — an async-native queue that
removes the need for this bridge entirely.

**Grounding check tradeoff.** The agentic job verifies output with simple
string matching (does the recommendation mention a retrieved book?). This
catches fabricated out-of-corpus books but not in-corpus-but-poor
recommendations. A stricter LLM-based relevance grader would improve quality
at the cost of extra API calls per job.

## Known Limitations

- **No schema migrations** — the schema is created via `create_all`, so
  adding columns currently requires dropping the table. Production would use
  Alembic.
- **Celery `task_id` and job `id` are separate** — job cancellation would
  require storing the Celery task id alongside the job record.
- **Cost precision** — `estimated_cost` for small jobs rounds toward 0 in
  JSON output; storing micro-dollars or more decimal places would improve
  readability.

## Roadmap

- Retry / cancel logic for failed jobs.
- A dashboard listing all jobs with their eval metrics.
- Multi-model comparison (run the same query across providers, compare
  latency / cost / quality).