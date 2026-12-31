# Alumnx AI Labs Agent

A WhatsApp-style conversational agent for Alumnx AI Labs — built for the
AI FDE Talent Hunt (Dec 2026 – Jan 2027).

One chat interface, three jobs:

1. **Knowledge-based chat (Scope 1)** — answers about Alumnx programs, fees,
   cohorts, the founder and the Talent Hunt, grounded **only** in the official
   Knowledge Base. Not covered? The agent says so plainly instead of guessing.
   Conversations keep context across messages and survive across sessions.
2. **Resume → job recommendations (Scope 2)** — attach a PDF/DOCX resume in
   the chat; the agent extracts a structured profile, searches the live
   Alumnx Jobs portal over **MCP**, then re-ranks the results with its own fit
   scoring and shows the top jobs with links.
3. **Analytics, feedback & sentiment (Scope 3)** — every reply can be rated
   👍 / 😐 / 👎; when a user doesn't rate, the agent infers sentiment from the
   conversation. The dashboard shows question categories, sentiment **split by
   source (human vs AI-evaluated)**, feedback rate, and token consumption with
   estimated cost — per query, per stage and per conversation.

## Live demo

- App: https://alumnx-agent-vw1m.onrender.com (test login: any name — e.g. "Demo User")
- The dashboard tab is on the left sidebar.

## Architecture

```
React (WhatsApp-style UI)  ──SSE──▶  FastAPI  ──▶  Agent core
                                                  ├─ Router (deterministic code, no LLM)
                                                  ├─ RAG: ChromaDB (KB chunks) + Gemini
                                                  ├─ Resume analyzer (PyMuPDF/python-docx + Gemini JSON)
                                                  ├─ Job matcher (MCP search + own fit scoring, no LLM)
                                                  ├─ Sentiment evaluator (Gemini, only when unrated)
                                                  └─ Usage logger (tokens & ₹ per stage)
                                            SQLite (conversations, messages,
                                            feedback, token_usage, resumes)
```

- **LLM:** Gemini 3.1 Flash-Lite (via the FDE Talent Hunt key proxy) for all
  generation; `gemini-embedding-001` for retrieval.
- **Tools:** Alumnx Jobs MCP server — `search_jobs_by_resume` +
  `search_jobs_by_keyword` only. `post_job` is never called.
- Full flowcharts: see `docs/` (also submitted with the architecture form).

## Why these choices (short version)

| Choice | Why |
|---|---|
| FastAPI | Native async for SSE streaming; same language as the AI tooling |
| React + Vite | Component chat UI + Recharts dashboard; fast builds |
| ChromaDB | 54-chunk KB needs an embedded, zero-ops vector store, not a managed service |
| SQLite | Relational data (chats, feedback, token logs), no server to run |
| Flash-Lite everywhere | Grounded RAG doesn't need a bigger model; ~₹0.06/query keeps the ₹50 credit good for ~900 queries |
| Local resume parsing | Resumes are personal data — parsed in-process, never sent to third-party parsers |

## Run it locally

Prereqs: Python 3.11+, Node 18+.

```bash
# 1) backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then edit .env (see table below)

python -m app.ingest          # embed the Knowledge Base into ChromaDB (one-time)
uvicorn app.main:app --reload # http://localhost:8000

# 2) frontend (dev mode, proxies /api to :8000)
cd ../frontend
npm install
npm run dev                   # http://localhost:5173
```

Or run everything as one service: `cd frontend && npm install && npm run build`,
then just use http://localhost:8000 (FastAPI serves `frontend/dist`).

### Environment variables (`backend/.env`)

| Variable | What |
|---|---|
| `GEMINI_FDE_TALENT_HUNT_KEY` | Your hunt API key (required) |
| `ALUMNX_MCP_URL` | Your personal MCP link from https://alumnx.com/jobs → "Connect through MCP" (required for live job search) |
| `CHAT_MODEL` | default `gemini-3.1-flash-lite` |
| `EMBED_MODEL` | default `gemini-embedding-001` |

Keys live **only** in `.env`, which is git-ignored. Never in code, commits or
the demo video.

### Connecting the jobs portal (MCP)

1. Sign in at https://alumnx.com/jobs (Google account).
2. Top-right → **Connect through MCP** → copy your personal link.
3. Put it in `backend/.env` as `ALUMNX_MCP_URL` and restart.
4. Without it, the app still runs — resume analysis works and the agent says
   the jobs portal isn't connected.

## Cost tracking (measured, not guessed)

Every Gemini call's `usage_metadata` is logged to `token_usage` with the
estimated cost (Gemini 3.1 Flash-Lite: $0.25/M input, $1.50/M output;
embeddings $0.15/M; $1 ≈ ₹90.9). Measured averages from the live app:

| Flow | Tokens (in+out) | Cost |
|---|---|---|
| One knowledge query (top-8 RAG + answer) | ~2,000 | **₹0.05–0.06** |
| Resume flow (extract + recommend) | ~2,600 | ₹0.06–0.07 |
| KB ingestion (one-time, 54 chunks) | ~10k | ₹0.14 |

So the ₹50 (~$0.55) starting credit covers roughly **900 queries**. The
dashboard's "API budget left" KPI reads the proxy's usage endpoint live.

## Evaluation (ground-truth test set)

`backend/scripts/eval_retrieval.py` runs the 35-question set
(`docs/kb_eval_questions.md`): 30 KB questions + 5 out-of-KB traps.

- **Recall: 30/30** — the expected KB section is retrieved for every question.
- **Traps: 5/5 fallback** — every out-of-KB question gets the honest
  "I don't have that in the Alumnx Knowledge Base yet…" answer.
- Interesting finding: similarity scores **cannot** separate in-KB from
  out-of-KB questions (trap questions score 0.59–0.73 because they are
  topically related). So the design does **not** hard-gate on similarity —
  retrieval always supplies candidates and the grounded generation step makes
  the answered/not-covered call. That's why the honest fallback works.

## Security & privacy

- API key and MCP link only in environment variables; `.env` git-ignored.
- Resumes are stored in a private directory, never on a public URL, and are
  treated as untrusted data in prompts (injection-safe).
- Only `search_jobs_by_*` MCP tools are wired in; `post_job` is never called.
- Note: the hunt's Gemini proxy logs requests (organizers can see them), so
  test only with your own or made-up resumes — which the rules require anyway.

## Deployment (Render, single service)

`render.yaml` is included. Build:

```
pip install -r backend/requirements.txt && cd frontend && npm install && npm run build && cd ..
```

Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT --app-dir backend`

Set `GEMINI_FDE_TALENT_HUNT_KEY` and `ALUMNX_MCP_URL` in the Render
dashboard. Attach a persistent disk mounted at `backend/data` so SQLite,
ChromaDB and uploads survive restarts (the KB re-ingests automatically on
first boot if the index is empty).

## Project structure

```
backend/
  app/
    main.py           FastAPI routes (chat SSE, upload, feedback, analytics)
    agent.py          knowledge path: retrieve -> ground -> stream -> log
    jobs.py           resume path: parse -> extract -> MCP search -> fit-score
    sentiment.py      human feedback + AI fallback inference
    analytics.py      dashboard aggregation
    rag.py ingest.py  ChromaDB retrieval + KB ingestion
    llm.py            Gemini proxy wrapper (all usage captured)
    prompts.py        the agent's system prompts (as shared with Alumnx)
    models.py db.py config.py cost.py
  scripts/
    eval_retrieval.py 35-question ground-truth eval
    make_fake_resume.py  made-up resume generator for testing
  data/kb_chunks.json the chunked Knowledge Base (section-aware, 54 chunks)
frontend/
  src/  React app: chat UI, job cards, dashboard (Recharts)
docs/  architecture flowcharts + eval question set
```
