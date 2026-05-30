# Evaluation Layer Design (MiroFish SA)

> This is the core differentiator over MiroFish. MiroFish predicts but never measures. We measure.
> **Constraint**: Eval must work on Gemini 3 Flash free tier and minimal compute. No heavy ML models.

---

## 1. What Gets Measured (6 Metrics)

### Metric 1: Sentiment Trajectory Accuracy
**Definition**: Pearson correlation between simulated sentiment per round and real-world ground-truth sentiment timeline.

**How computed**:
- For each simulated round, extract all agent posts. Run `TextBlob` or `VADER` sentiment (English) OR a lightweight rule-based Urdu sentiment lexicon.
- Ground truth: scraped Reddit/Twitter sentiment for that event timeline.
- Score = `(pearson_r + 1) / 2` → normalized to `[0, 1]`.

**Tooling**: `scipy.stats.pearsonr`. No heavy ML.

---

### Metric 2: Event Outcome Fidelity
**Definition**: Did the simulation's final narrative correctly predict the actual historical outcome?

**How computed**:
- LLM-as-a-Judge prompt (see Section 3) compares simulated report conclusion to `ground_truth_outcome` (200-word human-curated summary).
- Judge outputs score `1-5`.
- Normalized: `score / 5` → `[0, 1]`.

**Why LLM judge?** There is no deterministic algorithm for "did it predict the future correctly." Gemini 3 Flash is free and strong enough for this rubric.

---

### Metric 3: Topic Coverage Recall
**Definition**: Of the key themes present in real discourse, how many appeared in the simulation?

**How computed**:
1. Ground truth provides `key_topics`: list of 10 phrases (e.g., "inflation", "IMF deal", " petrol prices").
2. Extract top 50 most frequent noun phrases from simulated posts using `RAKE` or `YAKE` (lightweight, no LLM).
3. For each ground-truth topic, check if any simulated phrase has cosine similarity > 0.7 (using `bge-m3` embeddings).
4. `recall = hits / len(key_topics)` → `[0, 1]`.

---

### Metric 4: Narrative Coherence Score
**Definition**: Is the final report internally consistent and grounded in the seed knowledge graph?

**How computed**:
1. Sample 10 claims from the report (extract sentences with factual assertions).
2. For each claim, query Kùzu graph: is there a path of length ≤ 2 supporting this claim?
3. `score = supported_claims / total_claims` → `[0, 1]`.

**Alternative if Kùzu path search is too slow**: Use Chroma semantic search. For each claim, embed it and search the original document chunks. If top-1 similarity > 0.75, count as supported.

---

### Metric 5: Agent Stance Consistency
**Definition**: Do agents maintain their assigned persona political/cultural stances throughout the simulation?

**How computed**:
1. Every 6 rounds, sample 1 post per agent.
2. LLM prompt: "Given this agent's initial stance: {stance}, classify this post as SUPPORT, OPPOSE, or NEUTRAL toward that stance."
3. `consistency = (posts_aligned / total_posts)` → `[0, 1]`.
4. Average across all agents.

**Cost control**: Only sample 3 agents per consistency check, not all 12. That's 6 LLM calls per simulation.

---

### Metric 6: Hallucination Rate
**Definition**: Fraction of simulated posts that introduce entities/facts not present in the seed data.

**How computed**:
1. Run GLiNER NER on all simulated posts. Collect all entities.
2. Run GLiNER NER on the original seed documents. Collect all seed entities.
3. Any simulated entity not in seed entities or not a common stop-word (e.g., "Pakistan", "today") is flagged.
4. `rate = flagged_posts / total_posts` → `[0, 1]`.
5. For scoring, we want LOW hallucination. Final metric: `1 - hallucination_rate`.

---

## 2. Backtesting Mechanics (Step by Step)

### Step 0: Ground Truth Dataset
Build `backend/data/ground_truth/events.json`:
```json
[
  {
    "event_id": "budget-2024-06-12",
    "title": "Pakistan Federal Budget 2024-25",
    "date": "2024-06-12",
    "seed_documents": ["...news article text...", "...another..."],
    "ground_truth_timeline": {
      "hours": [0, 1, 2, ..., 72],
      "sentiment": [0.1, 0.2, -0.1, ...]
    },
    "ground_truth_outcome": "Despite opposition protests, the budget passed. Social media sentiment shifted from anger to resignation after 48 hours.",
    "key_topics": ["inflation", "IMF deal", "salary increase", "tax burden", "opposition walkout"]
  }
]
```

**Data sources**: Reddit r/pakistan threads, Dawn/ET articles, GDELT events.

### Step 1: Replay Simulation
```python
async def backtest_event(event: GroundTruthEvent):
    # 1. Build graph from seed docs
    graph = await knowledge.build(event.seed_documents)
    
    # 2. Compute pre-sim confidence
    confidence = compute_confidence(graph, event.key_topics)
    
    # 3. Run simulation (frozen config)
    sim = await simulation_runner.run(
        graph=graph,
        config=FROZEN_CONFIG,  # same hyperparams every time
        max_rounds=36
    )
    
    # 4. Extract simulated timeline
    sim_timeline = extract_sentiment(sim.actions_jsonl)
    
    # 5. Run full metric suite
    scores = eval_engine.score(sim, event)
    
    # 6. Persist
    eval_db.insert(
        event_id=event.event_id,
        pre_sim_confidence=confidence,
        sentiment_trajectory=scores["sentiment_trajectory"],
        outcome_fidelity=scores["outcome_fidelity"],
        topic_coverage=scores["topic_coverage"],
        narrative_coherence=scores["narrative_coherence"],
        stance_consistency=scores["stance_consistency"],
        hallucination_rate=scores["hallucination_rate"],
        total_cost_usd=scores["cost"],
        duration_seconds=scores["duration"]
    )
```

### Step 2: Aggregate
After running on N events:
```python
# Compute mean/std per metric
# Identify worst event type
# Auto-generate markdown report
```

### Step 3: Cost Tracking
Every LLM call during eval logs its `model`, `input_tokens`, `output_tokens`, `cost_usd` to `eval_ledger.jsonl`. The eval report includes a "cost per simulation" row.

---

## 3. LLM-as-a-Judge Prompt Template

**Model**: Gemini 3 Flash (free tier, fast, good at rubric-following).

**System prompt**:
```markdown
You are an expert analyst evaluating AI-generated social simulations against known historical outcomes.
You must be strict but fair. Output ONLY valid JSON.
```

**User prompt**:
```markdown
## Ground Truth Event
Title: {event_title}
Date: {event_date}
Actual Outcome: {ground_truth_outcome}

## Simulated Outcome
{simulated_report_summary}

## Simulated Key Posts (Sample of 10)
{sampled_posts}

## Evaluation Criteria
Score 5 — Captured dominant sentiment, key narratives, and final outcome with high fidelity.
Score 3 — Captured some aspects but missed major narratives or misjudged outcome direction.
Score 1 — Largely inconsistent with ground truth. Contains obvious hallucinations.

## Instructions
1. List 3 points of agreement.
2. List 3 points of divergence.
3. Flag any hallucinations (claims not in seed data).
4. Provide score (1-5), 2-sentence justification, and confidence (high/medium/low).

## Output Format
Respond ONLY in this JSON:
{
  "agreements": ["..."],
  "divergences": ["..."],
  "hallucinations": ["..."],
  "score": 3,
  "justification": "...",
  "confidence": "medium"
}
```

**Variance reduction**: Run the judge 3 times per simulation and take the median score. Gemini 3 Flash is free enough for this.

---

## 4. Pre-Simulation Confidence Score

Before OASIS runs, compute how "rich" the seed graph is:

```python
def compute_confidence(graph, key_topics) -> float:
    # Component 1: Graph richness
    node_count = graph.node_count()
    edge_count = graph.edge_count()
    richness = min(1.0, node_count / 40) * 0.5 + min(1.0, edge_count / 60) * 0.5
    
    # Component 2: Topic coverage
    covered = 0
    for topic in key_topics:
        results = chroma.query(topic, n_results=1)
        if results["distances"][0][0] < 0.3:  # close semantic match
            covered += 1
    coverage = covered / len(key_topics)
    
    # Weighted
    confidence = richness * 0.6 + coverage * 0.4
    return round(confidence, 2)  # 0.0 to 1.0
```

**UI display**:
- 0.0 - 0.4: Red badge "Low Confidence — Seed data may be insufficient"
- 0.4 - 0.7: Yellow badge "Moderate Confidence"
- 0.7 - 1.0: Green badge "High Confidence"

---

## 5. CI Eval Gate (Post-Simulation)

```python
QUALITY_SCORE_WEIGHTS = {
    "outcome_fidelity": 0.35,
    "sentiment_trajectory": 0.25,
    "narrative_coherence": 0.25,
    "topic_coverage": 0.15
}

def quality_gate(scores: dict) -> tuple[bool, str]:
    weighted = sum(scores[k] * w for k, w in QUALITY_SCORE_WEIGHTS.items())
    
    if weighted < 0.55:
        return False, f"Quality score {weighted:.2f} below 0.55 threshold. Report flagged for review."
    
    if scores["hallucination_rate"] > 0.20:
        return False, f"Hallucination rate {scores['hallucination_rate']:.2f} exceeds 20%. Report marked Unverified."
    
    return True, f"Quality score {weighted:.2f}. Report passed all gates."
```

**Frontend behavior**:
- If gate fails: show orange warning banner on report. Disable "Download PDF" button. Show specific reason.
- If gate passes: show green "Verified by Eval Layer" badge.

---

## 6. Eval Ledger Schema (SQLite)

```sql
CREATE TABLE eval_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL,
    run_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    pre_sim_confidence REAL,
    sentiment_trajectory REAL,
    outcome_fidelity REAL,
    topic_coverage REAL,
    narrative_coherence REAL,
    stance_consistency REAL,
    hallucination_rate REAL,
    quality_score REAL,
    gate_passed BOOLEAN,
    total_cost_usd REAL,
    duration_seconds REAL,
    judge_json TEXT  -- raw JSON output from LLM judge
);
```

---

## 7. JSONL Traces (Per-Simulation)

Each simulation writes `backend/data/logs/sim_{id}.jsonl`:
```json
{"ts": "2024-06-12T10:00:00Z", "stage": "graph_build", "duration_ms": 4500, "cost_usd": 0.00}
{"ts": "2024-06-12T10:00:05Z", "stage": "oasis_round", "round": 1, "agent_id": "agent_7", "action": "CREATE_POST", "cost_usd": 0.001}
{"ts": "2024-06-12T10:05:00Z", "stage": "eval_metric", "metric": "sentiment_trajectory", "value": 0.72}
```

These are read by the frontend's "Cost Dashboard" to show token burn per simulation.
