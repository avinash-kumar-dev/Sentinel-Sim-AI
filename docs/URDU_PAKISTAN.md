# Urdu / Pakistan-Specific Challenges (MiroFish SA)

> Domain: Pakistani political, economic, and social events. Languages: Urdu (Arabic script), Roman Urdu (Latin script), English code-switching.

---

## 1. Tokenization & Embedding Model Choices

### The Problem
Standard LLM tokenizers (GPT BPE, Llama SentencePiece) fragment Urdu heavily because they were trained primarily on English. A 100-character Urdu sentence can become 180+ tokens, inflating API costs and diluting semantic quality.

### The Fix
| Decision | Choice | Why |
|----------|--------|-----|
| **Generation LLM** | Gemini 3 Flash | Google's tokenization includes much better multilingual coverage. Urdu is tokenized more efficiently than in Llama/Mistral. |
| **Embedding model** | `BAAI/bge-m3` | State-of-the-art multilingual embeddings (100+ languages). Explicitly strong on Urdu and code-switched text. Run locally on CPU via `sentence-transformers`. |
| **Chunk size** | ~300 characters with 30 overlap | Urdu is information-dense. Smaller chunks preserve semantic boundaries better than English-style 500-char chunks. |

### Roman Urdu Handling
- **Do NOT transliterate** Roman Urdu back to Urdu script. Modern LLMs and `bge-m3` handle Roman Urdu in Latin script natively.
- **Standardize common misspellings** in preprocessing:
  - `kya` / `kiya` / `kia` → `kya`
  - `haal` / `hal` → `haal`
  - `main` / `mein` / `mn` → `main`
  - `nahi` / `nai` / `nhi` → `nahi`
- **System prompt note**: Add to all LLM calls: "The user may write in Roman Urdu (Latin script representing Urdu sounds). Respond in the same script mix as the input unless asked otherwise."

---

## 2. Persona Generation for Pakistani Social Archetypes

MiroFish personas are generic/global. Pakistani social media has distinct, recognizable archetypes. We must inject these into `persona_generator.py`.

### Archetypes to Implement
| Archetype | % Distribution | Traits | Language Preference |
|-----------|---------------|--------|-------------------|
| Urban Liberal | 15% | Secular, pro-democracy, anti-establishment, PTI-leaning or neutral | English + Roman Urdu |
| Religious Conservative | 20% | Pro-Islamization, anti-West, supportive of blasphemy laws | Urdu script + Arabic phrases |
| PTI Partisan | 15% | Pro-Imran Khan, anti-PDM, populist | Roman Urdu + English |
| PML-N Partisan | 12% | Pro-Nawaz, pro-business, Punjab-centric | Punjabi + Roman Urdu |
| PPP Partisan | 10% | Pro-Bhutto, Sindh-centric, left-leaning | Sindhi/Urdu + Roman Urdu |
| Karachi Business | 10% | Pro-market, tax-averse, pragmatic | English |
| Rural Landlord | 10% | Conservative, agriculture-focused, patronage politics | Punjabi/Urdu |
| Diaspora (Gulf/US/UK) | 8% | Remittance-focused, nostalgic, critical of Pakistan politics | English + Roman Urdu |

### Implementation
- Fork `oasis_profile_generator.py`.
- Replace demographic sampler with Pakistan Census 2023 distributions (age pyramid, provinces, urban/rural).
- Add fields: `political_affiliation`, `sectarian_sensitivity`, `language_preference`, `province`.
- LLM prompt: "Generate a persona for a {archetype} from {province}, age {age}. They primarily tweet in {language_pref}. Include their bio, persona narrative, political stance, and active hours."

---

## 3. Seed Data Sources

### 3.1 News (English)
- **Dawn.com** — RSS feeds available. `https://www.dawn.com/feeds/` 
- **The Express Tribune** — RSS available.
- **The News International** — RSS available.
- Scraping: Use `newspaper4k` + `requests`. Respect `robots.txt`.

### 3.2 News (Urdu)
- **Geo News Urdu**, **ARY News Urdu**, **92 News**
- These often lack RSS. Scrape article text + headline.
- For v1, manual upload of Urdu articles is acceptable. Live scraping is a stretch goal.

### 3.3 Social Media (Ground Truth for Backtesting)
- **Reddit r/pakistan** — Free PRAW API. Excellent for sentiment timelines. Historical threads by searching keywords + date ranges.
- **Reddit r/chutyapa** — Meme/satire culture. Good for capturing sarcasm and Roman Urdu nuance.
- **Twitter/X**: `snscrape` for historical tweets by hashtag (e.g., `#Budget2024`, `#ImranKhan`). No API key. Fragile but functional for a demo.
- **GDELT Project**: Free BigQuery dataset. Filter `Actor1Geo_CountryCode = 'PK'`. Provides automated sentiment scores + event summaries. Perfect for backtesting ground truth.

### 3.4 Curating Ground Truth
For backtesting, we need:
1. **Event date** + **seed articles** from that date.
2. **Social media snapshot**: Reddit thread sentiment over 72 hours.
3. **Outcome paragraph**: 200 words summarizing what actually happened.

**Start with 5 high-impact events**:
1. Pakistan Federal Budget 2024-25 (June 2024)
2. Imran Khan arrest aftermath (May 2023)
3. IMF deal approval (July 2023)
4. PSX major crash (date TBD)
5. Election 2024 results week (Feb 2024)

---

## 4. Multilingual Model Recommendations

Pakistani social media is **tri-lingual**: English words, Urdu grammar, Roman Urdu spelling, Arabic religious phrases.

| Model | Role | Why |
|-------|------|-----|
| **Gemini 3 Flash** | Primary (simulation, NER/RE, report, judge) | Excellent multilingual, free tier generous, efficient tokenization. |
| **OpenRouter: mistralai/mistral-7b-instruct:free** | Overflow / backup | Free tier available. Slightly worse Urdu than Gemini but acceptable for overflow. |
| **OpenRouter: meta-llama/llama-3.1-8b-instruct:free** | Overflow / backup | Another free option if Mistral is rate-limited. |

### Prompting Strategy for Code-Switching
Always include this in system prompts:
```markdown
You may receive text in Urdu (Urdu script), Roman Urdu (Latin script), or English.
Pakistani social media frequently code-switches between these languages.
Respond in the same language mix as the input unless explicitly asked to use a specific language.
```

---

## 5. Cultural & Political Sensitivity

### The Problem
Simulating Pakistani politics can generate inflammatory content (sectarian, anti-military, anti-India, etc.). A portfolio project should not become a vector for hate speech.

### The Fix
1. **Agent stances are simulated, not endorsed**: UI disclaimers: "All personas are synthetic. Views expressed are simulated and do not reflect real individuals."
2. **Content filter**: Run a lightweight toxicity check on simulated posts. If toxicity score > threshold, rewrite or drop the post. Use a simple keyword list for v1 (Urdu/English slurs + inflammatory phrases).
3. **No real names for sensitive personas**: Do not generate personas named after real politicians. Use archetypes only.
4. **Ground truth only**: Backtest against real public events, not private individuals.

---

## 6. Urdu-Specific NLP Tools

| Task | Tool | Notes |
|------|------|-------|
| Sentiment analysis | `urduhack` or `nltk` + custom lexicon | Lightweight. For v1, VADER on Roman Urdu + English chunks is acceptable. |
| NER | GLiNER (`urchade/gliner_multi_phrase`) | Zero-shot multilingual. Handles Urdu and Roman Urdu entities. |
| Transliteration | **Skip it** | Not needed for this pipeline. Keep text in original script. |
| Stop words | Custom list | Combine English stop words + common Urdu particles (کا, کی, میں, اور, کے). |

---

## 7. Data Augmentation (If Needed)

If you can't find enough ground truth data, synthetically generate "historical outcomes" using Gemini 3 Flash:
- Prompt: "You are a Pakistani political analyst. Summarize the public reaction to [event] based on these news articles. What was the dominant sentiment after 72 hours? What narratives emerged?"
- Label this as `synthetic_ground_truth` in the eval ledger. It's weaker than real social media data but acceptable for a portfolio demo.
