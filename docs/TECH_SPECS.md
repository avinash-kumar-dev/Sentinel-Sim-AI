# Technical Specifications (MiroFish SA)

> Resource constraints: DigitalOcean $6/mo droplet (1GB RAM), Gemini 3 Flash free tier, OpenRouter free tier overflow. Must run locally without Docker for DBs.

---

## 1. Backend Architecture

### Why FastAPI over Django?
- **Async/SSE streaming** is native in FastAPI. Django needs Channels + Daphne + Redis — three extra services we can't afford on a 1GB droplet.
- **Single-file lightweight** — `main.py` + routers scales naturally. Django's ORM, admin, and middleware are bloat we don't need.
- **OpenAPI docs auto-generated** — looks professional for a portfolio project.
- You already have production FastAPI experience.

### 1.1 FastAPI Structure
```
backend/
├── main.py                 # App factory, mount static files
├── config.py               # Pydantic Settings, .env loader
├── dependencies.py         # Shared deps: DB sessions, LLM client
├── routers/
│   ├── graph.py            # POST /graph/build, GET /graph/status
│   ├── simulation.py       # POST /sim/start, GET /sim/status, SSE /sim/stream
│   ├── report.py           # POST /report/generate, GET /report/stream
│   └── eval.py             # POST /eval/backtest, GET /eval/results
├── services/
│   ├── ingestion.py          # Text extraction, Urdu normalize, Firecrawl
│   ├── templates.py          # Event templates (Budget, Election, IMF Deal, etc.)
│   ├── ner_re.py
│   ├── knowledge.py        # Kùzu + Chroma unified facade
│   ├── persona_generator.py
│   ├── simulation_runner.py
│   ├── report_agent.py
│   ├── eval_engine.py
│   └── llm_client.py
├── models/
│   └── schemas.py          # Pydantic models shared across layers
├── utils/
│   ├── urdu_normalize.py
│   └── json_serde.py
├── oasis_scripts/          # Forked from MiroFish
└── data/
    ├── ground_truth/
    ├── uploads/
    └── db/
```

### 1.2 Config (`backend/config.py`)
```python
class Settings(BaseSettings):
    GEMINI_API_KEY: str
    OPENROUTER_API_KEY: str | None = None
    
    # Paths
    DATA_DIR: Path = Path("backend/data")
    KUZU_DB_PATH: Path = Path("backend/data/db/kuzu")
    CHROMA_PERSIST_DIR: Path = Path("backend/data/db/chroma")
    SQLITE_DB_PATH: Path = Path("backend/data/db/app.db")
    
    # LLM
    PRIMARY_MODEL: str = "gemini-3-flash"
    PRIMARY_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta"
    FALLBACK_MODEL: str = "mistralai/mistral-7b-instruct:free"
    FALLBACK_BASE_URL: str = "https://openrouter.ai/api/v1"
    
    # Simulation defaults (user overrideable, backend enforces max)
    DEFAULT_MAX_ROUNDS: int = 36        # User can override up to 72
    DEFAULT_AGENT_COUNT: int = 12       # User can override up to 20
    MAX_ROUNDS: int = 72
    MAX_AGENTS: int = 20
    
    # Firecrawl (optional — for live article fetching)
    FIRECRAWL_API_KEY: str | None = None
    
    class Config:
        env_file = ".env"
```

### 1.3 Unified LLM Client (`services/llm_client.py`)
One class wraps both providers with automatic fallback.

```python
class LLMClient:
    def __init__(self):
        self.primary = OpenAI(api_key=settings.GEMINI_API_KEY, 
                               base_url=settings.PRIMARY_BASE_URL)
        self.fallback = OpenAI(api_key=settings.OPENROUTER_API_KEY,
                                base_url=settings.FALLBACK_BASE_URL) if settings.OPENROUTER_API_KEY else None
    
    def chat(self, messages, model=None, json_mode=False, temperature=0.7):
        # Try Gemini first. On rate-limit or error, fallback to OpenRouter.
        # If json_mode=True, append {"type": "json_object"} or equivalent system prompt.
```

**Gemini 3 Flash specifics:**
- Use `models/gemini-3-flash-001` via OpenAI-compatible endpoint.
- For JSON mode: add `response_format={"type":"json_object"}` in the API call (Gemini supports this natively now).
- Context window: 1M tokens. More than enough.
- Rate limit: 1,500 requests/day. If building backtests, batch overnight.

---

## 2. Knowledge Layer

### 2.1 Why Kùzu + Chroma?

| Concern | Neo4j | Qdrant | Kùzu | Chroma |
|---------|-------|--------|------|--------|
| Server needed? | Yes (Docker) | Yes (Docker) | No (embedded) | No (embedded) |
| RAM on 1GB droplet | ~300MB | ~200MB | ~50MB | ~100MB |
| Cypher support | Full | No | Subset | No |
| LangChain integration | Excellent | Good | New but usable | Excellent |
| Deployment complexity | Medium | Medium | Zero | Zero |

**Decision**: Kùzu for graph, Chroma for vectors. Both are embedded, file-backed Python libraries. No Docker containers for DBs.

### 2.2 Kùzu Setup (`services/knowledge.py`)
```python
import kuzu

db = kuzu.Database(str(settings.KUZU_DB_PATH))
conn = kuzu.Connection(db)

# Schema (Cypher DDL)
conn.execute("CREATE NODE TABLE Entity(name STRING, type STRING, summary STRING, PRIMARY KEY (name))")
conn.execute("CREATE REL TABLE REL(FROM Entity TO Entity, relation STRING, source_doc STRING, MANY_MANY)")
```

**Limitation**: Kùzu does not yet have advanced full-text search. We rely on Chroma for semantic retrieval and Kùzu for structured graph queries.

### 2.3 Chroma Setup
```python
import chromadb
client = chromadb.PersistentClient(path=str(settings.CHROMA_PERSIST_DIR))
collection = client.get_or_create_collection("documents")
```

**Embedding function**: Use `sentence_transformers` directly, not Chroma's default (which downloads models repeatedly).

```python
from sentence_transformers import SentenceTransformer
model = SentenceTransformer("BAAI/bge-m3")

def embed(texts: list[str]) -> list[list[float]]:
    return model.encode(texts, normalize_embeddings=True).tolist()
```

### 2.4 Unified Knowledge Facade
```python
class KnowledgeStore:
    def add_document(self, doc_id, text, chunks):
        # 1. GLiNER NER + Gemini RE → Kùzu nodes/edges
        # 2. Embed chunks → Chroma
    
    def graph_search(self, cypher_query: str):
        return kuzu_conn.execute(cypher_query)
    
    def semantic_search(self, query: str, n=5):
        q_emb = embed([query])[0]
        return chroma_collection.query(query_embeddings=[q_emb], n_results=n)
```

## 2.5 Ingestion Service (`services/ingestion.py` + `services/templates.py`)

### Ingestion Modes
1. **Manual Upload**: PDF/TXT/MD via multipart upload → `PyMuPDF` + plain text extraction.
2. **Text Paste**: Raw text body posted directly.
3. **Event Template**: User selects a template (e.g., "Pakistan Budget 2024-25"). System injects pre-defined seed prompts and ontology hints.
4. **Firecrawl URL**: User pastes a Dawn/ET/news URL. Backend calls Firecrawl API to fetch clean article text.

### Firecrawl Integration
```python
from firecrawl import FirecrawlApp

class FirecrawlClient:
    def __init__(self):
        self.app = FirecrawlApp(api_key=settings.FIRECRAWL_API_KEY)
    
    def scrape(self, url: str) -> str:
        # Returns markdown-formatted clean text
        result = self.app.scrape_url(url, params={"formats": ["markdown"]})
        return result["markdown"]
```

**Free tier limits**: 500 credits/month. One `scrape_url` call = 1 credit. Sufficient for demo + light usage.

### Event Templates (`services/templates.py`)
Pre-built templates inject:
- `ontology_hints`: suggested entity types (e.g., `FinanceMinister`, `TaxPolicy`, `OppositionParty` for Budget events)
- `seed_topics`: hot topics to bias the simulation
- `default_persona_bias`: sentiment presets per archetype

Templates are JSON files in `backend/data/templates/`:
```json
{
  "id": "budget-2024",
  "name": "Pakistan Federal Budget 2024-25",
  "description": "Annual budget announcement and public reaction",
  "ontology_hints": ["FinanceMinister", "TaxPolicy", "IMF", "OppositionParty", "PublicSector"],
  "seed_topics": ["salary increase", "tax burden", "IMF conditions", "deficit"],
  "persona_bias": {
    "Urban Liberal": -0.3,
    "Religious Conservative": 0.0,
    "Karachi Business": -0.5
  }
}
```

---

## 3. Urdu / Roman Urdu Preprocessing (`utils/urdu_normalize.py`)

```python
import re

class UrduNormalizer:
    def normalize(self, text: str) -> str:
        # 1. Normalize Urdu-specific Unicode ranges
        # 2. Remove Urdu diacritics (kasra, fatha, etc.) for embedding
        # 3. Standardize Roman Urdu spellings (common variations)
        # 4. Keep English as-is (code-switching is valid)
        return cleaned_text
```

**Roman Urdu variations to standardize:**
- `kya` / `kiya` / `kia` → `kya`
- `haal` / `hal` → `haal`
- `main` / `mein` / `mn` → `main`

Do NOT transliterate Roman Urdu back to Urdu script. Modern embedding models and Gemini handle Roman Urdu in Latin script natively.

---

## 4. Simulation IPC (Replacing File-Based IPC)

MiroFish uses filesystem JSON files (`ipc_commands/`, `ipc_responses/`). We replace this with SQLite for robustness.

```python
# ipc_table schema
CREATE TABLE ipc_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    direction TEXT,  -- 'command' or 'response'
    payload TEXT,      -- JSON
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

`SimulationRunner` writes commands to this table. The OASIS subprocess polls it. Responses are written back to the same table. This is simpler than Redis and avoids running another service.

---

## 5. Observability

### 5.1 Why NOT Langfuse self-hosted?
Requires PostgreSQL + ClickHouse + Redis. Too heavy for a 1GB droplet.

### 5.2 What we use instead
1. **Structured JSONL logs** (`backend/data/logs/sim_*.jsonl`) — one per simulation run.
2. **SQLite eval ledger** (`backend/data/db/app.db` table `eval_runs`) — queryable, lightweight.
3. **Optional**: Langfuse Cloud free tier (5,000 traces/month). If we integrate it, it's a thin SDK wrapper. If we don't, the SQLite ledger is enough for the demo.

**Decision**: Phase 1 uses JSONL + SQLite only. Phase 2 optionally adds Langfuse Cloud SDK if time permits. Do NOT self-host Langfuse.

---

## 6. Deployment Spec (DigitalOcean)

### 6.1 Droplet Spec
- **Size**: Basic Droplet, 1 GB RAM / 1 vCPU / 25 GB SSD ($6/mo)
- **OS**: Ubuntu 22.04 (LTS)
- **Region**: Bangalore or Singapore (closest to Pakistan for demo latency)

### 6.2 Setup Steps
```bash
# On fresh droplet
sudo apt update && sudo apt upgrade -y
sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile

# Install Docker
sudo apt install docker.io docker-compose -y

# Clone repo
git clone <repo>
cd MiroFish-SA

# Build and run
docker-compose up -d
```

### 6.3 `docker-compose.yml` (Single Container)
```yaml
version: "3.8"
services:
  app:
    build: .
    ports:
      - "80:8000"
    env_file:
      - .env
    volumes:
      - ./backend/data:/app/backend/data
    restart: unless-stopped
    # No separate DB containers!
```

**Why single container?** Kùzu and Chroma are in-process. No need for separate services. We build a single Docker image with Python + backend code, and serve the React frontend as static files from FastAPI (`app.mount("/", StaticFiles(...), ...)`).

### 6.4 Environment Variables on DO
Use `.env` file copied to droplet manually (or DO App Platform env vars). Do NOT commit `.env`.

---

## 7. Performance Guardrails

Given the 1GB RAM limit:

1. **Cut simulation size**: Default 12 agents, 36 rounds (not 20 agents / 72 rounds). Halves LLM token usage and RAM.
2. **Embed on CPU**: `bge-m3` runs on CPU; no GPU needed. First embedding call is slow (model load), subsequent are fast.
3. **Lazy-load GLiNER**: Only load the model on first NER call, not at startup.
4. **SQLite WAL mode**: Enable Write-Ahead Logging for concurrent reads during simulation.
5. **Chunking strategy**: 300 chars with 30 overlap for Urdu (smaller than English because Urdu is denser).

---

## 8. Security Notes

1. `.env` is in `.gitignore`. It holds `GEMINI_API_KEY`. If leaked, regenerate key in Google AI Studio.
2. No auth layer for v1 (portfolio demo). If deployed publicly, add a simple API key middleware in `main.py`.
3. File upload limits: 10MB max, whitelist PDF/TXT/MD only.
4. CORS: Restrict to your DO domain in production, allow `localhost` in dev.
