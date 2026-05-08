# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

VDTS (Virtual Digital Therapeutic System) is a medical AI agent platform with a React frontend and 9 FastAPI microservices. Each agent implements a **Perceive → Decide → Execute → Learn** closed loop.

## Common Commands

```bash
# Install Python dependencies
pip install -r requirements.txt

# Configure environment (edit .env after copy)
cp .env.example .env

# Start individual service for development
python -m services.api_gateway.main          # :8000
python -m services.agent_engine.main         # :8001
python -m services.medication_agent.main     # :8002
python -m services.data_collection_agent.main # :8003
python -m services.intervention_agent.main   # :8004
python -m services.efficacy_agent.main       # :8005
python -m services.rag_service.main          # :8006
python -m services.knowledge_graph.main      # :8007
python -m services.rl_optimizer.main         # :8008

# Frontend dev server (proxies /api → :8000)
cd frontend && npm run dev       # :3000
cd frontend && npm run build

# Docker (all services)
docker-compose up -d
```

API docs at `http://localhost:8000/docs` when the gateway is running.

## Architecture

**Request flow:** React frontend → API Gateway (`:8000`) → Agent Engine (`:8001`) for intent recognition → downstream agents (`:8002`–`:8008`).

**Service map (each is a standalone FastAPI app):**

| Service | Port | Purpose |
|---------|------|---------|
| `api_gateway` | 8000 | Single entry point — auth, routing, LLM config management. Routes to all downstream services via `httpx.AsyncClient`. |
| `agent_engine` | 8001 | Intent recognition + task decomposition into DAG subtasks with dependency ordering and parallel group detection. |
| `medication_agent` | 8002 | Drug interaction checks, contraindication screening, medication reminders. Uses Function Calling with predefined tool definitions. |
| `data_collection_agent` | 8003 | Multi-modal health data ingestion (text, lab reports, structured, device). Classifies data type, runs a cleaning → normalization → structuring pipeline, assesses quality. |
| `intervention_agent` | 8004 | Generates personalized health plans (medication reminders, diet, exercise, recheck). Adjusts strategy weights based on adherence/efficacy feedback. |
| `efficacy_agent` | 8005 | Compares health indicators before/after intervention, computes efficacy scores (0–100), produces attribution analysis, triggers alerts for high-risk changes. |
| `rag_service` | 8006 | Medical RAG using ChromaDB for vector storage + embedding-based semantic search. Bootstraps 7 default Chinese medical knowledge documents on init. |
| `knowledge_graph` | 8007 | NetworkX-based medical KG (drugs, diseases, symptoms, examinations) with treatment/contraindication/interaction edges. |
| `rl_optimizer` | 8008 | DQN trainer learning optimal intervention policies via an MDP health simulator. Also hosts the `EfficacyFlywheel` for tracking attribution cycles. |

**Key patterns:**
- Every agent module exposes a global singleton instance (e.g., `medication_agent = MedicationAgent()`) imported by the corresponding FastAPI `main.py`.
- The API Gateway routes to downstream services by service URL map defined inline in `main.py`, using `httpx.AsyncClient`.
- All agents follow the same 4-phase `run()` method: `perceive()` → `decide()` → `execute()` → `learn()`.
- The orchestrator uses rule-based intent matching as fallback when LLM JSON parsing fails (`_rule_based_intent`).
- `.env` is read at both startup and runtime (LLM settings can be hot-reloaded via the gateway's `/api/v1/settings/llm` endpoints).

## Shared Module (`shared/`)

- `config.py` — Pydantic `Settings` object reading from `.env`. Singleton `settings` imported everywhere.
- `database.py` — SQLAlchemy async engine + `get_db` dependency. `init_db()` creates all tables on gateway startup.
- `llm/client.py` — OpenAI-compatible async client with `chat_completion()`, `chat_with_tools()`, `get_embedding()`. Client is lazily initialized and cached globally.
- `llm/prompts.py` — System prompt strings for each agent type.
- `models/` — SQLAlchemy ORM models: `Patient`, `HealthRecord`, `MedicationRecord`, `DrugInteraction`, `InterventionPlan`, `EfficacyAssessment`, `AgentTask`, `RLExperience`.
- `utils/logger.py` — Loguru config: stdout (DEBUG in debug mode) + daily rotating file in `logs/`.
- `utils/security.py` — JWT create/decode + bcrypt password hashing + PII masking utilities.

## Frontend (`frontend/`)

React 18 + TypeScript + Ant Design + Vite. Five pages: Dashboard, MedicationAssistant, HealthRecords, InterventionPlan, EfficacyReport. All API calls go through `src/services/api.ts` which creates an axios instance with baseURL `/api/v1`. Vite proxies `/api` to `http://localhost:8000` in dev mode.

## Mock Data

The medication agent has hardcoded dictionaries for `DRUG_INTERACTIONS_DB` and `DRUG_CONTRAINDICATIONS_DB` — 5 entries each, covering common drugs like aspirin, ibuprofen, metformin, warfarin, cephalosporins. The RAG service seeds 7 Chinese medical knowledge documents covering hypertension, diabetes, hyperlipidemia, drug interactions, chronic disease review schedules, rational drug use principles, and lifestyle interventions. The knowledge graph seeds 9 drugs, 8 diseases, 8 symptoms, and 8 examination types with treatment/contraindication/interaction edges.
