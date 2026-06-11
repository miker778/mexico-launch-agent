# Mexico Business Launch Agent

> **AI Agents Challenge — Track 1: Build (Net-New Agents)**

An autonomous multi-agent system that guides founders through the legal, regulatory, and financial process of launching a business in Mexico. Users chat with a conversational agent; the system orchestrates 9 specialized AI sub-agents in parallel to deliver a personalized, grounded launch roadmap in minutes.

**Live demo:** https://mexico-launch-agent-119398050439.us-central1.run.app

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         USER (Web Chat UI)                                  │
│                    FastAPI  /api/chat_stream  (NDJSON)                      │
└────────────────────────────────┬────────────────────────────────────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │     ORCHESTRATOR        │  LlmAgent
                    │  mexico_launch_agent    │  Gemini 2.0 Flash
                    │  • Classifies persona   │  + Google Search
                    │  • Collects: business   │
                    │    type, location,      │
                    │    employees, brand     │
                    │  • Triggers pipeline    │
                    └────────────┬────────────┘
                                 │  tool call → run_launch_pipeline()
                    ┌────────────▼────────────┐
                    │    LAUNCH PIPELINE      │  SequentialAgent
                    │    launch_pipeline      │
                    └──────┬──────────┬───────┘
                           │          │
              ┌────────────▼──────┐   │
              │   INTEL PHASE     │   │  ParallelAgent — 5 agents run concurrently
              │   intel_phase     │   │
              └──┬──┬──┬──┬───┬──┘   │
                 │  │  │  │   │      │
    ┌────────────▼┐ │  │  │ ┌─▼──────────────┐
    │ RESEARCHER  │ │  │  │ │   BRAND AGENT  │  SequentialAgent
    │  researcher │ │  │  │ │   brand_agent  │
    │  • Legal    │ │  │  │ └──┬─────────────┘
    │    entity   │ │  │  │    │
    │    reqs     │ │  │  │  ┌─▼──────────────┐
    │  • Checklist│ │  │  │  │ TRADEMARK      │  LlmAgent
    │  + Search   │ │  │  │  │ SEARCHER       │  + Google Search
    └─────────────┘ │  │  │  │ trademark_     │
                    │  │  │  │ searcher       │
         ┌──────────▼┐ │  │  └─────────────┬──┘
         │  MARKET   │ │  │                │
         │  AGENT    │ │  │  ┌─────────────▼──┐
         │  market_  │ │  │  │ DOMAIN CHECKER │  LlmAgent
         │  agent    │ │  │  │ domain_checker │  + Google Search
         │  • Market │ │  │  │ • .com/.mx     │
         │    sizing │ │  │  │   availability │
         │  • Local  │ │  │  └────────────────┘
         │    permits│ │  │
         │  + Search │ │  │
         └───────────┘ │  │
                       │  │
            ┌──────────▼┐ │
            │ FUNDING   │ │
            │  AGENT    │ │
            │  funding_ │ │
            │  agent    │ │
            │  • INADEM  │ │
            │  • NAFIN   │ │
            │  • CDMX    │ │
            │    grants  │ │
            │  + Search  │ │
            └───────────┘ │
                          │
               ┌──────────▼┐
               │    SAT    │
               │   AGENT   │
               │  sat_agent│
               │  • RFC reg│
               │  • CFDI   │
               │    regime │
               │  + Search │
               └───────────┘

              ┌─────────────────────────────────────┐
              │            VALIDATOR                │  LlmAgent
              │            validator                │
              │  • Cross-checks all intel findings  │
              │  • Flags conflicts / missing data   │
              └─────────────────┬───────────────────┘
                                │
              ┌─────────────────▼───────────────────┐
              │           DOC BUILDER               │  LlmAgent (output_schema)
              │           doc_builder               │
              │  • Assembles structured JSON plan   │
              │  • Timeline (min/max days)          │
              │  • Cost table (MXN + USD for        │
              │    foreign founders)                │
              │  • Phase checklist                  │
              │  • Market / funding / SAT notes     │
              │  • Brand conflict level             │
              └─────────────────┬───────────────────┘
                                │
              ┌─────────────────▼───────────────────┐
              │         GCS PERSISTENCE             │
              │   gs://$GCS_BUCKET/launch-{id}.json │
              └─────────────────┬───────────────────┘
                                │
              ┌─────────────────▼───────────────────┐
              │         DASHBOARD UI                │
              │   /dashboard/{tracking_id}          │
              │   • Cost breakdown                  │
              │   • Phase timeline                  │
              │   • Market / funding / SAT cards    │
              │   • Brand trademark status          │
              │   • Download plan (PDF-style)       │
              └─────────────────────────────────────┘
```

---

## Agent Inventory

| Agent | Type | Tools | Purpose |
|---|---|---|---|
| `mexico_launch_agent` | `LlmAgent` (Orchestrator) | Google Search | Conversational intake — classifies persona, collects business details, triggers pipeline |
| `launch_pipeline` | `SequentialAgent` | — | Top-level pipeline container |
| `intel_phase` | `ParallelAgent` | — | Runs 5 research agents concurrently |
| `researcher` | `LlmAgent` | Google Search | Legal entity requirements, step-by-step checklist, cost estimates |
| `brand_agent` | `SequentialAgent` | — | Brand research pipeline (trademark → domain) |
| `trademark_searcher` | `LlmAgent` | Google Search | IMPI trademark conflict search for the business name |
| `domain_checker` | `LlmAgent` | Google Search | `.com` / `.mx` domain availability check |
| `market_agent` | `LlmAgent` | Google Search | Market sizing, local permits (CDMX vs other states) |
| `funding_agent` | `LlmAgent` | Google Search | Government grants: INADEM, NAFIN, state programs |
| `sat_agent` | `LlmAgent` | Google Search | Current SAT tax regime, RFC registration, CFDI requirements |
| `validator` | `LlmAgent` | — | Cross-validates all intel, flags gaps or conflicts |
| `doc_builder` | `LlmAgent` | `output_schema` | Assembles final structured JSON plan, persists to GCS |

---

## Supported Personas

| Persona | Entity Type | Timeline |
|---|---|---|
| Mexican founder, fast-track | RESICO (Persona Física) | 14–30 days |
| Foreign founder | Extranjero con empresa extranjera | 45–90 days |
| Digital seller / freelancer | Vendedor Digital (RESICO) | 14–30 days |
| Solo professional | Persona Física con Actividad Empresarial | 14–45 days |
| Small team | SAS (Sociedad por Acciones Simplificada) | 10–45 days |
| Partnership | SRL de CV | 30–90 days |
| Corp / investor-ready | SA de CV | 30–120 days |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Agent framework | Google ADK 2.0.0 (`google-adk`) |
| LLM | Gemini 2.0 Flash (via Vertex AI) |
| Grounding | `google.adk.tools.google_search` (6 of 9 agents) |
| Structured output | ADK `output_schema` (Pydantic) on `doc_builder` |
| API server | FastAPI + NDJSON streaming |
| Persistence | Google Cloud Storage (JSON blobs, `launch-{id}.json`) |
| Container | Docker → Cloud Run (us-central1) |
| Frontend | Vanilla JS (no framework) — chat + dashboard + landing |

---

## Stream API

`POST /api/chat_stream` returns `application/x-ndjson`. Each line is a JSON event:

```jsonc
{"type": "progress", "agent": "researcher",    "text": "Analyzing legal structure..."}
{"type": "progress", "agent": "trademark_searcher", "text": "Searching IMPI..."}
{"type": "progress", "agent": "domain_checker", "text": "Checking domain availability..."}
{"type": "progress", "agent": "market_agent",  "text": "Researching market..."}
{"type": "progress", "agent": "funding_agent", "text": "Finding funding programs..."}
{"type": "progress", "agent": "sat_agent",     "text": "Verifying SAT requirements..."}
{"type": "progress", "agent": "validator",     "text": "Validating all findings..."}
{"type": "progress", "agent": "doc_builder",   "text": "Building your launch plan..."}
{"type": "text",     "content": "Here's your plan..."}
{"type": "dashboard","tracking_id": "launch-7330620b"}
```

The frontend shows a **per-agent animated progress overlay** during pipeline execution, then redirects to the dashboard on the `dashboard` event.

---

## Data Flow

```
User message
  → Orchestrator (classifies: entity type, location, employees, brand name)
      → run_launch_pipeline() tool call
          → intel_phase (parallel):
              researcher        → legal entity + checklist
              trademark_searcher→ IMPI brand conflict
              domain_checker    → domain availability
              market_agent      → market data + permits
              funding_agent     → grant programs
              sat_agent         → SAT/RFC requirements
          → validator           → cross-check & flag issues
          → doc_builder         → structured JSON (output_schema)
              → save_launch_plan() → GCS blob
                  → tracking_id returned to orchestrator
                      → NDJSON dashboard event → frontend redirect
```

---

## Setup

### Prerequisites
- Google Cloud project with Vertex AI API enabled
- `GOOGLE_CLOUD_PROJECT` set and authenticated (`gcloud auth application-default login`)
- GCS bucket for plan persistence (optional — falls back to `/tmp`)

### Local development

```bash
cp .env.example .env
# Edit .env with your GCP project

uv sync
uv run python -m app.main
# → http://localhost:8080
```

### Docker

```bash
docker build -t mexico-launch-agent .
docker run -p 8080:8080 \
  -e GOOGLE_CLOUD_PROJECT=your-project \
  -e GCS_BUCKET=your-bucket \
  -v ~/.config/gcloud:/root/.config/gcloud \
  mexico-launch-agent
```

### Cloud Run

```bash
gcloud run deploy mexico-launch-agent \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars GOOGLE_CLOUD_PROJECT=your-project,GCS_BUCKET=your-bucket,GOOGLE_GENAI_USE_VERTEXAI=true
```

---

## Why ADK?

- **`ParallelAgent`** runs 5 intel agents simultaneously — cutting research time vs sequential execution
- **`SequentialAgent`** enforces trademark-before-domain ordering within `brand_agent`
- **`output_schema`** on `doc_builder` guarantees a typed JSON plan (no regex parsing of LLM output)
- **`google_search` grounding** ensures legal/tax data is current, not hallucinated from training data
- **`Runner` + `InMemorySessionService`** maintain conversation state across multi-turn intake

---

## Key Files

```
agents/
  orchestrator.py      # root_agent — conversational intake + pipeline trigger
  launch_pipeline.py   # SequentialAgent wrapping intel_phase → validator → doc_builder
  intel_phase.py       # ParallelAgent: researcher, brand_agent, market_agent, funding_agent, sat_agent
  brand_agent.py       # SequentialAgent: trademark_searcher → domain_checker
  researcher.py        # Legal entity research + checklist
  market_agent.py      # Market sizing + municipal permits
  funding_agent.py     # Government grant programs
  sat_agent.py         # SAT/RFC/CFDI requirements
  validator.py         # Cross-validation of all intel
  doc_builder.py       # Structured JSON plan builder (output_schema)
  tools.py             # save_launch_plan / get_launch_plan (GCS), TIMELINES data
app/
  main.py              # FastAPI server, NDJSON streaming, session management
  frontend/
    index.html         # Landing page (personas, architecture, tech spec)
    chat.html          # Chat UI with per-agent animated pipeline overlay
    dashboard.html     # Launch plan dashboard (costs, timeline, intel cards)
Dockerfile
pyproject.toml
.env.example
```
