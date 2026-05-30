# Build Plan (MiroFish SA)

> Solo developer, ~7 weeks focused time.
> Constraint: DigitalOcean $6/mo droplet, Gemini 3 Flash free tier, OpenRouter free overflow.

---

## Phase 1: Core Simulation Working (Weeks 1–3)

**Goal**: End-to-end simulation runs locally on a Pakistani event. No eval, no UI polish.

### Week 1: Backend Scaffold + Knowledge Layer + Ingestion
- [ ] Day 1-2: Set up FastAPI project structure (`main.py`, `config.py`, routers). **Decision: FastAPI over Django** (async/SSE native, no extra services needed).
- [ ] Day 2-3: Integrate `llm_client.py` with Gemini 3 Flash + OpenRouter fallback.
- [ ] Day 3-4: **Kùzu + Chroma setup**: schema design, `knowledge.py` facade, `bge-m3` embeddings on CPU.
- [ ] Day 4-5: **Firecrawl + templates**: Build `ingestion.py` (manual upload + URL scrape) and `templates.py` (pre-defined event templates with ontology hints).
- [ ] Day 5-7: **Urdu preprocessor**: Unicode normalization, Roman Urdu standardization rules.

**Deliverable**: `POST /graph/build` accepts text, PDF, or Dawn/ET URL (via Firecrawl) and returns a built Kùzu graph + Chroma index. Test with a Dawn news article.

### Week 2: NER/RE + Persona + Simulation Runner
- [ ] Day 8-10: **NER/RE pipeline**: GLiNER for entities, Gemini JSON mode for relations.
- [ ] Day 10-12: **Persona generator**: Fork MiroFish's `oasis_profile_generator.py`. Adapt for Pakistani archetypes (urban liberal, religious conservative, PTI/PML-N/PPP partisan, diaspora, rural, Karachi business).
- [ ] Day 12-14: **Simulation runner**: Fork `run_twitter_simulation.py`. Replace file-based IPC with SQLite IPC bridge.

**Deliverable**: `POST /sim/start` runs a 12-agent, 12-round simulation and writes `actions.jsonl`.

### Week 3: Report Agent + Frontend Shell
- [ ] Day 15-17: **Report agent**: Reimplement in LangGraph. Tools: `semantic_search` (Chroma), `graph_search` (Kùzu), `interview_agent` (SQLite IPC).
- [ ] Day 17-19: **Frontend init**: Run `scripts/init-frontend.sh`. Build UploadPage and SimulationPage (basic forms + SSE stream display).
- [ ] Day 19-21: Integration testing. Fix bugs. Ensure one full flow works: upload → graph → sim → report.

**Deliverable**: Working local app. Anyone can `git clone`, `pip install`, `npm install`, and run a simulation.

**What can be deferred**:
- Reddit platform (Twitter only).
- Persona archetype fine-tuning (use generic Pakistani profiles).
- Report streaming sections (generate whole report at once for speed).
- Advanced template gallery (start with 3 templates: Budget, Election, IMF Deal).

**Single most important thing to get right**:
> **The graph build quality.** If Kùzu contains garbage entities/relations, the simulation has no foundation. Spend extra days here if needed. Test with 3 different Pakistani news articles and manually inspect the graph.

---

## Phase 2: Eval Layer + Observability (Weeks 4–5)

**Goal**: Backtesting works, metrics compute, LLM-as-a-Judge runs, pre/post-sim gates exist.

### Week 4: Ground Truth + Backtesting + Metrics
- [ ] Day 22-23: **Curate initial ground-truth events**: Start with 3-5 events (Pakistan Budget 2024, Imran Khan arrest, etc.). Scrape Reddit r/pakistan threads for sentiment timelines. **Ground truth dataset grows dynamically** — no fixed cap.
- [ ] Day 24-25: **Backtesting module**: `replay.py` that replays each event through the graph build + simulation pipeline with frozen config. New events can be added anytime.
- [ ] Day 26-28: **Implement 6 metrics**:
  1. Sentiment trajectory (VADER + Pearson)
  2. Topic coverage (RAKE + embedding similarity)
  3. Narrative coherence (claim vs graph search)
  4. Hallucination rate (GLiNER entity overlap)
  5. Stance consistency (LLM classify, sampled agents)
  6. Outcome fidelity (LLM judge prompt)

**Deliverable**: `POST /eval/backtest` runs on 5 events and writes results to SQLite.

### Week 5: Judge + Confidence + Gates + Frontend Dashboard
- [ ] Day 29-30: **LLM-as-a-Judge**: Implement judge prompt, run 3x per simulation for variance reduction, store raw JSON.
- [ ] Day 31-32: **Pre-sim confidence score**: `compute_confidence()` based on graph richness + topic coverage.
- [ ] Day 33-34: **CI eval gate**: Hard thresholds, UI badges, report flagging logic.
- [ ] Day 35: **Eval dashboard frontend**: Score cards, Recharts trajectory chart, cost breakdown table.

**Deliverable**: Full eval dashboard visible in React UI. Running a simulation now shows confidence score before and eval scores after.

**What can be deferred**:
- Langfuse Cloud integration (SQLite ledger is enough for v1).
- Statistical rigor (5 events is a demo, not a paper).
- Cost optimization (get it working first).

**Single most important thing to get right**:
> **The judge prompt consistency.** Run the judge 5 times on the same simulation output. If scores vary wildly (> 1 point std), refine the rubric and add few-shot examples in the prompt. An inconsistent judge ruins the eval layer's credibility.

---

## Phase 3: Urdu Tuning + Polish + Deployment (Weeks 6–7)

**Goal**: App handles Urdu gracefully, UI is polished, deployed on DigitalOcean with a live demo.

### Week 6: Urdu-Specific Tuning + Frontend Polish
- [ ] Day 36-38: **Embedding tuning**: Ensure `bge-m3` handles Urdu chunks well. Adjust chunk size to 300 chars. Test semantic search with Urdu queries.
- [ ] Day 38-40: **Frontend polish**: Dark mode toggle, responsive layout, animation on score cards, eval report PDF export.
- [ ] Day 41-42: **Political archetype refinement**: Adjust persona distribution based on Pakistan 2023 census (provinces, urban/rural split).

### Week 7: Deployment + README + Demo
- [ ] Day 43-45: **DigitalOcean deployment**: Docker Compose on $6 droplet. Add swap. Test on live droplet.
- [ ] Day 46-47: **README**: Architecture diagram, quick start, eval results screenshot, tech stack table.
- [ ] Day 48-49: **Demo video**: 3-minute Loom showing upload → simulate → eval dashboard.
- [ ] Day 50: Buffer for bug fixes.

**Deliverable**: Public GitHub repo with clean README. Live URL on DigitalOcean. Demo video linked in README.

**What can be deferred**:
- Live RSS/Twitter scraping (manual upload is fine for portfolio).
- Urdu-script UI (English UI analyzing Urdu content is acceptable).
- Advanced report citations (link to graph nodes).

**Single most important thing to get right**:
> **The deployed app must not crash.** A broken live demo kills credibility. Deploy early in Week 7 and spend remaining days stress-testing, not adding features.

---

## Milestone Summary

| Phase | Milestone | Success Criteria |
|-------|-----------|-----------------|
| Phase 1 | Core sim works | Upload article → graph → 12-agent sim → report, all locally, < 10 min total |
| Phase 2 | Eval layer ships | Backtest initial events, all 6 metrics compute, judge prompt consistent, gates flag bad reports |
| Phase 3 | Live demo | Deployed on DO, public README, 3-min demo video, handles Urdu input gracefully |

---

## Risk Mitigation

| Risk | Mitigation |
|------|-----------|
| Gemini 3 Flash rate limits during backtesting | Spread backtests across nights. Use OpenRouter free tier overflow. |
| Kùzu bugs or missing features | Have a fallback: if Kùzu breaks, store graph as NetworkX + JSON for v1. Switch back to Kùzu when stable. |
| OASIS subprocess IPC fails | SQLite IPC is simple; if it fails, fall back to MiroFish's file-based IPC temporarily. |
| 1GB DO droplet OOM | Cut defaults: 10 agents, 24 rounds. Add 2GB swapfile. |
| No ground truth data | Use Reddit r/pakistan threads + GDELT. Start with 3, grow dynamically. |
