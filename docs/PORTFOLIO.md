# Portfolio Framing & Open Questions (MiroFish SA)

---

## 1. Portfolio Framing

### Technical Version (for ATS and Senior Engineers)
> "Built a multi-agent social simulation engine with a FastAPI backend, embedded Kùzu/Chroma hybrid knowledge layer, and OASIS-driven agent swarms, featuring a custom backtesting pipeline and LLM-as-a-Judge eval layer with 6 RAGAS-style metrics to measure prediction fidelity against historical Pakistani ground truth."

### Impact Version (for Hiring Managers and Product-Focused Roles)
> "Developed an AI system that simulates how Pakistani public opinion evolves after major events — complete with a backtesting module that scores its own predictions against real historical outcomes, giving stakeholders confidence in forecasted narratives before making strategic decisions."

### Differentiation Version (Why This Is Better Than MiroFish)
> "Where MiroFish predicts social dynamics but never measures if it was right, this system ships with a rigorous eval layer — backtesting against real events, 6 coherence metrics, and LLM-as-a-Judge scoring — making it the first open-source social simulation engine for South Asia that benchmarks its own accuracy."

---

## 2. GitHub README Structure

```
# MiroFish SA — South Asian Social Simulation Engine

[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)]()
[![License](https://img.shields.io/badge/license-MIT-green.svg)]()

> Multi-agent social simulation for Pakistan/South Asia with a built-in evaluation layer.

## Live Demo
[DigitalOcean Link]

## Architecture
[ASCII diagram or image]

## Quick Start
```bash
# Local setup
```

## Eval Layer
[Screenshot of eval dashboard]
[Table of backtest results]

## Tech Stack
FastAPI | Kùzu | Chroma | Gemini 3 Flash | OASIS | React 18 | shadcn/ui

## License
MIT
```

---

## 3. Decisions Log (Resolved)

These questions were decided before coding started. If you change any, update this file.

### Q1: Ingestion Mode — DECIDED: Templates + Firecrawl Hybrid
- **Manual upload** and **text paste** are always available.
- **Event templates** (Budget, Election, IMF Deal) provide pre-configured ontology hints and persona biases.
- **Firecrawl free tier** fetches live article text from Dawn/ET/news URLs on demand (500 credits/mo).
- This gives users speed (templates) and flexibility (manual/Firecrawl).

### Q2: Simulation Scale — DECIDED: Default 12 agents / 36 rounds, user override up to 20/72
- Backend enforces `MAX_AGENTS=20` and `MAX_ROUNDS=72` to prevent OOM and rate-limit abuse.
- UI provides sliders with the default pre-selected.

### Q3: Observability — DECIDED: SQLite + JSONL First, Langfuse Optional Later
- Phase 1 and 2 use structured JSONL logs + SQLite eval ledger.
- Langfuse Cloud free tier (5,000 traces/mo) can be added in Phase 3 if time permits — it's a thin SDK wrapper, not a blocker.
- Self-hosted Langfuse is **explicitly rejected** (needs PostgreSQL + ClickHouse + Redis).

### Q4: Ground Truth Dataset — DECIDED: Dynamic, No Fixed Cap
- Start with 3-5 curated events in Phase 2.
- Dataset grows as new events are added. No hard limit.
- Each event labeled: `source: real_social` (Reddit scraped) or `source: synthetic` (LLM-generated summary).

### Q5: UI Language — DECIDED: English UI, Multilingual Data
- Dashboard and controls are English.
- The app accepts and analyzes Urdu, Roman Urdu, and English code-switched input.
- This proves multilingual AI capability without adding RTL UI complexity.

### Q6: Platforms — DECIDED: Twitter Only for v1
- OASIS Twitter platform is forked and adapted.
- Reddit is a "coming soon" badge in the UI.
- Dual-platform simulation is a v2 feature.

### Q7: Embeddings — DECIDED: Local `bge-m3`
- `BAAI/bge-m3` runs locally via `sentence-transformers`.
- One-time ~2GB download. ~400MB RAM at runtime.
- Better Urdu quality than Gemini embedding API. Works offline.

### Q8: Backend Framework — DECIDED: FastAPI (rejected Django)
- FastAPI chosen for native async/SSE, auto-generated docs, and single-process lightweight deployment.
- Django would require Channels + Daphne + Redis for equivalent streaming — too heavy for a 1GB droplet.

---

## 4. What Makes This a Strong Portfolio Piece

| Weak Signal | Strong Signal (what we ship) |
|-------------|------------------------------|
| "I used LangChain" | "I architected a hybrid Kùzu/Chroma knowledge layer and wrote a custom evaluation framework" |
| "I built a chatbot" | "I built a multi-agent simulation with backtesting against historical ground truth" |
| "I deployed on AWS" | "I optimized a system to run on a $6/mo droplet with embedded DBs and free-tier LLMs" |
| "I used GPT-4" | "I designed a cost-aware pipeline that falls back between Gemini Flash and OpenRouter free tier" |
| "It works on my machine" | "Here's a live URL, a Loom demo, and a table of eval metrics" |

---

## 5. Next Step

Once you answer the 7 Open Questions, we proceed to Phase 1 coding. The context files in this repo are your single source of truth. Do not deviate without updating them.
