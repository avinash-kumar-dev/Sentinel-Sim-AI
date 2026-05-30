# SentinelSim — South Asian Social Simulation Engine

> **Project Goal**: Build a fully running, locally-deployable multi-agent social simulation engine focused on Pakistan/South Asia, with a rigorous evaluation layer, deployable on minimal resources (DigitalOcean droplet, free-tier LLMs).
> **Inspiration**: Forked/adapted from [MiroFish](https://github.com/...) architecture.
> **Core Differentiator**: MiroFish predicts but never measures. We ship with backtesting, RAGAS-style metrics, and LLM-as-a-Judge.

---

## Architecture Overview

```
User Input
    │ (Manual Upload / Paste Text / Event Template / Firecrawl URL)
    ▼
┌─────────────────────────────────────────────────────────────┐
│ INGESTION & PREPROCESSING (FastAPI)                        │
│ • Event templates (Budget, Election, IMF Deal, etc.)         │
│ • Firecrawl free tier — auto-fetch live news articles       │
│ • Urdu/Roman Urdu text normalizer                           │
│ • GLiNER (multilingual NER)                                 │
│ • LLM Relation Extraction (Gemini 3 Flash JSON mode)       │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ KNOWLEDGE LAYER (Embedded, Zero External DB Servers)       │
│ • Kùzu — embedded graph DB (Cypher-like), file-backed      │
│ • Chroma — embedded vector DB, file-backed                  │
│ • SQLite — simulation state, IPC, eval results, metadata   │
│ No Docker needed for DBs. Everything is in-process.         │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ SIMULATION ENGINE (OASIS, forked from MiroFish)            │
│ • Agent persona generator (Pakistani archetypes)            │
│ • OASIS Twitter platform (single platform for v1)           │
│ • SQLite IPC bridge (replaces MiroFish file-based IPC)      │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ EVALUATION LAYER (NEW — non-negotiable)                    │
│ • Backtesting pipeline (replay historical events)           │
│ • 6 custom metrics (sentiment, fidelity, coverage, etc.)   │
│ • LLM-as-a-Judge (Gemini 3 Flash)                           │
│ • Pre-simulation confidence + post-sim quality gate        │
│ • Simple SQLite eval ledger + JSONL traces                  │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ FRONTEND (React 18 + Vite + Tailwind + shadcn/ui)          │
│ • Upload & simulation view                                │
│ • Eval dashboard (scores, trajectories, cost)               │
│ • Report viewer (Markdown + charts)                         │
└─────────────────────────────────────────────────────────────┘
```

---

## Key Principles

1. **Local-first**: `git clone`, `pip install -r requirements.txt`, `python main.py` → works.
2. **Lightweight**: Single Python process, embedded DBs, ~500MB RAM total.
3. **Free-tier LLM**: Gemini 3 Flash (primary). OpenRouter free tier (fallback/judge if needed).
4. **No heavy infra**: No Neo4j server, no Redis server, no Qdrant server, no Langfuse self-hosted.
5. **Fork, don't rebuild**: Reuse MiroFish OASIS scripts, ontology logic, report-agent concept. Replace only what must change.

---

## Technology Stack

| Layer | Tech | Why |
|-------|------|-----|
| **Backend** | FastAPI + Uvicorn | Chosen over Django for native async/SSE. Single-file, lightweight. |
| **LLM (Primary)** | Gemini 3 Flash (Google AI Studio) | 1,500 req/day free, excellent multilingual, fast. |
| **LLM (Fallback)** | OpenRouter free tier | e.g., `mistralai/mistral-7b-instruct:free` for overflow. |
| **Graph DB** | Kùzu (embedded) | Zero server, file-backed, Cypher-like, <100MB RAM. |
| **Vector DB** | Chroma (embedded) | In-process, persistent, no server container. |
| **Simulation Engine** | OASIS / `camel-oasis` (forked) | Keep MiroFish scripts, adapt IPC to SQLite. |
| **Frontend** | React 18 + Vite + Tailwind + shadcn/ui | Standard, beautiful components, easy to bundle. |
| **NER** | GLiNER (small) | Zero-shot multilingual NER, runs on CPU. |
| **Live Data** | Firecrawl (free tier) | Auto-fetch + extract article text from URLs. 500 credits/mo. |
| **Deployment** | DigitalOcean Basic Droplet ($6/mo) or Docker Compose locally. | Single droplet runs everything. |
| **Observability** | Structured JSONL logs + SQLite eval ledger. Langfuse Cloud free tier optional. | Self-hosted Langfuse too heavy. |

---

## Directory Structure (Target)

```
sentinelsim/
├── AGENTS.md                     ← You are here
├── docs/
│   ├── TECH_SPECS.md
│   ├── EVAL_LAYER.md
│   ├── FRONTEND_GUIDE.md
│   ├── BUILD_PLAN.md
│   ├── URDU_PAKISTAN.md
│   └── PORTFOLIO.md
├── backend/
│   ├── main.py                   ← FastAPI entry point
│   ├── config.py                 ← Settings, LLM keys, paths
│   ├── routers/
│   │   ├── graph.py              ← Ontology, NER/RE, Kùzu build
│   │   ├── simulation.py         ← Start/monitor sim, SQLite IPC
│   │   ├── report.py             ← Report generation, streaming
│   │   └── eval.py               ← Backtest, metrics, judge
│   ├── services/
│   │   ├── ingestion.py          ← Text extraction, Urdu normalize, Firecrawl
│   │   ├── templates.py          ← Event templates (Budget, Election, etc.)
│   │   ├── ner_re.py             ← GLiNER + Gemini RE pipeline
│   │   ├── knowledge.py          ← Kùzu + Chroma wrappers
│   │   ├── persona_generator.py  ← Adapted from MiroFish
│   │   ├── simulation_runner.py  ← Forked from MiroFish
│   │   ├── report_agent.py       ← LangGraph ReACT agent
│   │   ├── eval_engine.py        ← Metrics + judge + confidence
│   │   └── llm_client.py         ← Unified Gemini + OpenRouter + Firecrawl client
│   ├── oasis_scripts/            ← Forked MiroFish OASIS runners
│   │   ├── run_twitter_simulation.py
│   │   └── action_logger.py
│   └── data/
│       ├── ground_truth/         ← Curated historical events
│       ├── uploads/              ← User uploads
│       └── db/                   ← SQLite files, Kùzu files, Chroma
├── frontend/
│   ├── index.html
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── components/
│   │   ├── pages/
│   │   └── lib/
│   ├── public/
│   └── package.json
├── scripts/
│   ├── init-frontend.sh          ← From web-artifacts-builder skill
│   └── bundle-artifact.sh        ← From web-artifacts-builder skill
├── requirements.txt
├── package.json (root)
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## Fork vs Build Fresh Summary

**Fork from MiroFish (adapt minimally):**
- `backend/scripts/run_twitter_simulation.py` → `backend/oasis_scripts/`
- `backend/app/services/ontology_generator.py` → `backend/services/`
- `backend/app/services/oasis_profile_generator.py` → `backend/services/persona_generator.py`
- Core simulation orchestration logic (SimulationManager, SimulationConfigGenerator)
- Report agent ReACT loop concept (but reimplement in LangGraph)

**Build Fresh (must be new):**
- FastAPI backend (replace Flask)
- Urdu / Roman Urdu preprocessor
- NER/RE pipeline (GLiNER + Gemini)
- Kùzu + Chroma knowledge layer (replace Zep Cloud)
- SQLite IPC bridge (replace file-based IPC)
- Evaluation layer (backtesting, metrics, judge, confidence)
- React + shadcn/ui frontend (replace Vue 3)
- Deployment config for DigitalOcean

---

## Resource Budget

| Component | RAM | Notes |
|-----------|-----|-------|
| FastAPI backend | ~100MB | Single Python process. |
| OASIS simulation | ~150MB | SQLite in-memory + agents. |
| Kùzu (embedded) | ~50MB | File-backed, memory-mapped. |
| Chroma (embedded) | ~100MB | With `bge-m3` embeddings. |
| GLiNER model | ~200MB | `urchade/gliner_multi_phrase` small variant. |
| **Total** | **~600MB** | Fits comfortably on a 1GB DO droplet with swap. |

---

## LLM Usage Budget (Free Tier)

| Task | Model | Est. Tokens / Run | Cost (Free Tier) |
|------|-------|-------------------|------------------|
| NER/RE + Ontology | Gemini 3 Flash | ~50K input, ~5K output | $0 (free tier) |
| Persona generation (20 agents) | Gemini 3 Flash | ~20K input, ~20K output | $0 |
| Simulation actions (72 rounds, 20 agents) | Gemini 3 Flash | ~200K input, ~50K output | $0 |
| Report generation | Gemini 3 Flash | ~30K input, ~10K output | $0 |
| LLM-as-a-Judge | Gemini 3 Flash | ~15K input, ~1K output | $0 |
| **Total / simulation** | | **~315K tokens** | **$0** |

> Gemini 3 Flash free tier: 1,500 requests/day (generous). For backtesting 10 events, you might hit limits. Use OpenRouter free tier (`mistralai/mistral-7b-instruct:free` or `meta-llama/llama-3-8b-instruct:free`) as overflow.

---

## Quick Start (Local)

```bash
# 1. Clone & setup
git clone <repo>
cd MiroFish-SA
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 2. Set keys
cp .env.example .env
# Edit .env: GEMINI_API_KEY=..., OPENROUTER_API_KEY=... (optional), FIRECRAWL_API_KEY=... (optional)

# 3. Run backend
uvicorn backend.main:app --reload --port 8000

# 4. Run frontend (new terminal)
cd frontend && npm install && npm run dev

# 5. Open http://localhost:5173
```

---

## Deployment (DigitalOcean)

1. Create a **Basic Droplet** (1GB RAM, 1 vCPU, $6/mo, Ubuntu 22.04).
2. Add swap: `sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile`
3. Install Docker + Docker Compose.
4. `git clone` repo, `docker-compose up -d`.
5. Nginx reverse proxy (optional) or use `docker-compose` port mapping.

See `docs/DEPLOY.md` for step-by-step.

---

## Status

This is a living document. Update it when architectural decisions change.
