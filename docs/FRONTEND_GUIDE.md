# Frontend Guide (MiroFish SA)

> Stack: React 18 + TypeScript + Vite + Tailwind CSS + shadcn/ui
> Based on the [Anthropic web-artifacts-builder skill](https://github.com/anthropics/skills/tree/main/skills/web-artifacts-builder).
> We use the same stack and initialization scripts for consistency.

---

## 1. Why This Stack?

| Requirement | How this stack solves it |
|-------------|-------------------------|
| Beautiful UI with minimal CSS effort | Tailwind + shadcn/ui (40+ pre-built accessible components) |
| Type safety | TypeScript (fewer runtime bugs, better IDE) |
| Fast dev server + easy build | Vite (instant HMR, optimized production builds) |
| Modern React patterns | React 18 (concurrent features, transitions) |
| Easy deployment | Vite builds to static files; FastAPI serves them |

We are **NOT** using Vue 3 (MiroFish's choice). React is more standard for AI/ML portfolios and integrates better with the shadcn ecosystem.

---

## 2. Project Initialization

Use the web-artifacts-builder init script approach:

```bash
# Run from repo root
bash scripts/init-frontend.sh mirofish-sa-frontend
cd frontend
```

**What the script creates:**
- React 18 + TypeScript via Vite
- Tailwind CSS 3.4.1 with CSS variables theming
- Path aliases (`@/components`, `@/lib`, etc.)
- 40+ shadcn/ui components pre-installed
- Radix UI primitives (accessibility built-in)

**After init, customize:**
```bash
# Install additional deps
npm install recharts axios react-router-dom

# Replace generated App.tsx with our pages
```

---

## 3. Design Guidelines

**CRITICAL: Avoid "AI slop".**
- ❌ No excessive center-aligned layouts
- ❌ No purple gradients everywhere
- ❌ No uniform massive rounded corners (use `rounded-md`, not `rounded-3xl` everywhere)
- ❌ No default Inter font unless it makes sense (use system font stack)

**Do this instead:**
- ✅ Left-aligned dashboards with clear hierarchy
- ✅ Subtle borders and shadows (Tailwind `border`, `shadow-sm`)
- ✅ Color-coded eval scores (red/yellow/green badges)
- ✅ Monospace font for logs and traces
- ✅ Dark mode support via CSS variables (shadcn/ui handles this)

---

## 4. Page Structure

```
src/
├── main.tsx              # Entry point, ReactDOM.createRoot
├── App.tsx               # Router setup (react-router-dom)
├── components/
│   ├── ui/               # shadcn/ui components (auto-generated)
│   ├── layout/
│   │   ├── Sidebar.tsx
│   │   ├── Header.tsx
│   │   └── PageWrapper.tsx
│   ├── upload/
│   │   ├── FileUploader.tsx
│   │   └── SourceSelector.tsx
│   ├── simulation/
│   │   ├── SimConfigForm.tsx
│   │   ├── RoundTimeline.tsx
│   │   └── AgentStream.tsx
│   ├── eval/
│   │   ├── ScoreCard.tsx
│   │   ├── TrajectoryChart.tsx   # Recharts line chart
│   │   ├── CostBreakdown.tsx
│   │   └── GateBadge.tsx
│   └── report/
│       ├── ReportViewer.tsx      # Markdown rendering
│       ├── SectionAccordion.tsx
│       └── SourceCitations.tsx
├── pages/
│   ├── UploadPage.tsx
│   ├── SimulationPage.tsx
│   ├── EvalDashboardPage.tsx
│   └── ReportPage.tsx
├── hooks/
│   ├── useSimulation.ts      # Polls /sim/status
│   ├── useEval.ts            # Fetches /eval/results
│   └── useSSE.ts             # Custom hook for SSE streams
├── lib/
│   ├── api.ts                # Axios instance
│   └── utils.ts              # cn() helper, formatters
└── types/
    └── index.ts              # Shared TS interfaces
```

---

## 5. Key Components Spec

### 5.1 Upload Page (`pages/UploadPage.tsx`)
**Tab-based layout** with 4 ingestion modes:

1. **Template Tab**: Select from pre-defined event templates (Budget 2024, Election, IMF Deal). Shows template description and biases. On select, POST `/graph/build` with template ID.
2. **Manual Paste Tab**: Large textarea for raw text (Urdu/English/Roman Urdu all valid). "Build Knowledge Graph" button → POST `/graph/build`.
3. **File Upload Tab**: Drag-and-drop zone for PDF/TXT/MD (shadcn `Dropzone` or custom `div` with `onDrop`). Extracts text server-side via `PyMuPDF`.
4. **Live URL Tab**: Input field for Dawn/ET/news URL. "Fetch Article" button calls Firecrawl backend → POST `/graph/build` with fetched text.

**Shared UI**: After any mode succeeds, show:
- Graph stats: "42 entities, 68 relations extracted"
- Pre-sim confidence badge (green/yellow/red)
- "Proceed to Simulation" button
- Loading spinner + progress text during build.

### 5.2 Simulation Page (`pages/SimulationPage.tsx`)
- Config form: sliders for agent count (4-20), rounds (12-72).
- Pre-simulation confidence badge (fetched from `/sim/confidence` after graph build).
- "Start Simulation" button.
- Live agent stream: SSE connection to `/sim/stream`.
  - Show cards: "Agent 7 (Urban Liberal) posted: 'This budget is a disaster...'"
  - Auto-scroll panel.
- Progress bar: round X / total.

### 5.3 Eval Dashboard (`pages/EvalDashboardPage.tsx`)
**This is the portfolio centerpiece.**
- Top row: 6 score cards with color coding:
  - Green ≥ 0.7, Yellow 0.4-0.69, Red < 0.4
- Middle: Recharts line chart comparing simulated vs ground-truth sentiment trajectory.
- Bottom: Cost breakdown bar chart (tokens by stage: graph build, sim, report, eval).
- Table: all backtest runs with sortable columns.
- Gate badge: "Verified" (green) or "Flagged" (orange) per report.

### 5.4 Report Page (`pages/ReportPage.tsx`)
- Markdown renderer for the generated report (`react-markdown`).
- Source citation sidebar: click claim → highlights supporting Kùzu graph path or document chunk.
- "Export as Markdown" button.

---

## 6. API Integration (`lib/api.ts`)

```typescript
import axios from "axios";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000",
  headers: { "Content-Type": "application/json" },
});

// Sim status polling
export const getSimStatus = (id: string) => api.get(`/simulation/${id}/status`);

// SSE for live simulation stream
export const createSimStream = (id: string) => {
  return new EventSource(`${api.defaults.baseURL}/simulation/${id}/stream`);
};
```

---

## 7. Styling Tokens (Tailwind Config)

Use the shadcn/ui default CSS variables. For eval-specific colors, add:

```css
/* globals.css */
:root {
  --score-high: 142 76% 36%;    /* green-600 */
  --score-mid: 45 93% 47%;      /* amber-500 */
  --score-low: 0 84% 60%;       /* red-500 */
}
```

Usage: `bg-[hsl(var(--score-high))]` etc.

---

## 8. Bundling & Deployment

### Local Dev
```bash
cd frontend
npm install
npm run dev      # Vite dev server on :5173
```

### Production Build
```bash
cd frontend
npm run build    # Outputs to dist/
```

### FastAPI Serves Static Files
In `backend/main.py`:
```python
from fastapi.staticfiles import StaticFiles
app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="static")
```

This means the deployed app is a single backend container serving the React SPA.

---

## 9. Responsive Design

- Sidebar collapses to hamburger on mobile.
- Eval dashboard cards stack vertically on small screens.
- Simulation stream font size reduces on mobile.
- Primary target: laptop/desktop (portfolio viewers). Mobile is nice-to-have.
