# AI Book Finder

An asynchronous natural-language book recommendation service. Users describe the kind of book they want in plain language, and the system uses an LLM to generate recommendations. Requests are processed asynchronously through a task queue so the API stays responsive under load, and results are persisted to PostgreSQL.

Built with FastAPI, Celery, Redis, PostgreSQL, and Groq — designed around a clean, layered architecture with a pluggable LLM provider abstraction.

## Why this design

A naive implementation would call the LLM directly inside the request handler and make the user wait several seconds for a response. This project instead offloads the LLM call to a background worker: the API accepts a request, creates a job record, enqueues the work, and immediately returns a `job_id`. The client polls a separate endpoint for the result. This keeps the API fast and lets workers scale independently of the web layer.

## Architecture

```
Client
  │  POST /jobs  { "query": "..." }
  ▼
FastAPI  ──①──►  PostgreSQL        (create job record, status=PENDING)
  │  ②
  ▼
Redis (broker)  ──►  Celery Worker  ──③──►  LLM Provider (Groq)
                          │  ④
                          ▼
                     PostgreSQL      (update job, status=SUCCESS, result=...)

Client
  │  GET /jobs/{job_id}
  ▼
FastAPI  ◄──  PostgreSQL            (read job status + result)
```

1. `POST /jobs` writes a `PENDING` job to PostgreSQL and returns its `job_id`.
2. The task is enqueued to Redis and the request returns immediately — no waiting on the LLM.
3. A Celery worker picks up the task and calls the LLM provider.
4. The worker writes the result back to PostgreSQL. The client retrieves it via `GET /jobs/{job_id}`.

PostgreSQL is the single source of truth for job state; Redis is used only as the message broker between the API and the workers.

## Project structure

The codebase is organized by responsibility rather than by file type, so each module has a single job:

| File | Responsibility |
|------|----------------|
| `app.py` | HTTP layer — routes, request/response handling only |
| `celery_app.py` | Task orchestration — defines the background job and its flow |
| `llm_provider.py` | LLM abstraction — the provider contract and its implementations |
| `repository.py` | Data access — all database reads and writes for jobs |
| `database.py` | Database connection and the `Job` model |
| `config.py` | Configuration loaded from environment variables |

### Pluggable LLM providers (Strategy pattern)

The LLM integration is defined by a `Protocol` (`LLMProvider`) that any provider implements:

```python
class LLMProvider(Protocol):
    def recommend(self, query: str) -> str: ...
```

`GroqProvider` is the production implementation. A `FakeProvider` returns canned data with no network calls, which makes it possible to run and test the full pipeline offline without hitting the real API. Swapping providers is a one-line change — the task logic that calls `llm.recommend(query)` never changes. This decouples business logic from any specific LLM vendor.

## Tech stack

- **FastAPI** — async web framework
- **Celery + Redis** — asynchronous task queue and message broker
- **PostgreSQL + SQLModel** — persistent job storage with async SQLAlchemy
- **Groq** — LLM inference (OpenAI-compatible API)

## Getting started

### Prerequisites

- Python 3.13
- PostgreSQL (running locally)
- Docker (for Redis) or a local Redis instance
- A Groq API key ([console.groq.com](https://console.groq.com))

### Setup

```bash
# Clone and enter the project
git clone https://github.com/xiaoqinglarayuan/ai-book-finder.git
cd ai-book-finder

# Create and activate a virtual environment
python3 -m venv env
source env/bin/activate

# Install dependencies
pip install -r requirements.txt
```

Create a `.env` file in the project root (see `.env.example`):

```
GROQ_API_KEY=your_groq_api_key_here
DATABASE_URL=postgresql+asyncpg://<user>@localhost:5432/ai_book_finder
```

Create the PostgreSQL database:

```bash
psql -U postgres -c "CREATE DATABASE ai_book_finder;"
```

Start Redis (via Docker):

```bash
docker run -d --name redis-ai -p 6379:6379 redis
```

### Running

The app needs three processes running at once. Open three terminals (all with the virtual environment activated):

```bash
# Terminal 1 — Redis is already running in Docker

# Terminal 2 — Celery worker
python -m celery -A celery_app worker -l info

# Terminal 3 — FastAPI server
python -m uvicorn app:app --reload
```

The database tables are created automatically on startup.

### Usage

Open the interactive API docs at [http://localhost:8000/docs](http://localhost:8000/docs).

**Submit a job:**

```bash
curl -X POST http://localhost:8000/jobs \
  -H "Content-Type: application/json" \
  -d '{"query": "a lighthearted mystery novel"}'
```

Response:

```json
{ "job_id": "8430fd30-85e4-4ac7-9eed-57c0a3fbd887", "status": "PENDING" }
```

**Check the result:**

```bash
curl http://localhost:8000/jobs/8430fd30-85e4-4ac7-9eed-57c0a3fbd887
```

Response:

```json
{
  "job_id": "8430fd30-85e4-4ac7-9eed-57c0a3fbd887",
  "query": "a lighthearted mystery novel",
  "status": "SUCCESS",
  "result": "1. ..."
}
```

## Roadmap

- Unit tests using `FakeProvider` for offline, deterministic testing
- Error handling and retries for LLM failures
- Matching recommendations against a real book database
