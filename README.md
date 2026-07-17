
# Quality 5 Agents - Local LLM Demo
### Qwen2.5:7B-Instruct + Ollama + Qdrant + Langfuse (local) + Docker Compose

This repo demonstrates the 5 High-ROI Quality agents that work great with a small local LLM (7B). All run 100% locally, no cloud.

## The 5 Agents (all work with qwen2.5:7b-instruct)

1. **Knowledge Navigator** - SOP Q&A with citation (SOP-003, SOP-021 etc)
2. **Similar Deviation Finder** - Find similar deviations from TrackWise sample
3. **Training Co-pilot** - Role-based training + quiz generation
4. **Complaint Triage** - Classify severity, reportability
5. **Audit Readiness** - List open Major/Critical for inspection

These are retrieval-heavy, generation-light - perfect for 7B. The other 4 from Top 9 (CAPA Writer, Change Impact, Investigation Co-pilot, Batch Review) need 14B/32B and are NOT included here.

## Architecture

```
sample_data/sops/*.pdf + trackwise/*.csv
        |
        v
  Ingestion -> Qdrant (quality_kb collection)
        |
        v
  5x Pydantic AI Agents (Ollama qwen2.5:7b-instruct)
        |
        v
  Streamlit UI (5 tabs) + Langfuse traces at localhost:3000
```

All services in docker-compose.yml:
- ollama:11434 - runs qwen2.5:7b-instruct
- qdrant:6333 - vector DB
- langfuse:3000 - observability (with postgres, redis, clickhouse, minio)
- app:8501 - Streamlit demo

## Quick Start

### 1. Clone and configure

```bash
git clone <this-repo>
cd quality-5-agents-demo
cp .env.example .env
# Edit .env if needed, defaults work for docker
```

Create Langfuse secret keys for docker:

```bash
# Generate random secrets
openssl rand -base64 32
# Put into .env NEXTAUTH_SECRET and SALT
```

### 2. Start all services

```bash
docker compose up -d
# Wait 30s for services to start
docker compose logs -f langfuse
# Wait until Langfuse says ready on :3000
```

### 3. Pull Qwen2.5:7B model (1 time, ~4.7GB)

```bash
docker exec -it quality-5-agents-demo-ollama-1 ollama pull qwen2.5:7b-instruct
# Check
docker exec -it quality-5-agents-demo-ollama-1 ollama list
```

### 4. Create Langfuse API keys

1. Open http://localhost:3000
2. Sign up first user
3. Create project "quality-demo"
4. Settings -> API Keys -> Create New -> copy public `pk-lf-...` and secret `sk-lf-...`
5. Paste into `.env`:

```ini
LANGFUSE_PUBLIC_KEY=pk-lf-xxx
LANGFUSE_SECRET_KEY=sk-lf-xxx
LANGFUSE_HOST=http://langfuse:3000
```

For host access, keep `http://localhost:3000` in .env, but inside docker it uses `http://langfuse:3000` - both are set in compose file.

Then restart app:

```bash
docker compose restart app
```

### 5. Run Ingestion

Open http://localhost:8501 -> sidebar -> Re-run Ingestion

Or via exec:

```bash
docker exec -it quality-5-agents-demo-app-1 python -m ingestion.pipeline
```

Expected: Ingested 30-40 points into Qdrant

Check Qdrant: http://localhost:6333/dashboard -> collection quality_kb

### 6. Test the 5 Agents

Open http://localhost:8501

**Tab 1 Navigator:** Ask "What is timeline for Major deviation closure?" -> Should cite SOP-003 v8.0 Sec 6.2 30 days

**Tab 2 Deviation Finder:** Paste "Bioburden excursion 12 CFU Grade C mAb-142 wet gloves" -> Should return DEV-2024-1845, DEV-2024-1721 with CAPA-2024-112

**Tab 3 Training:** Select Manufacturing Operator -> Should list SOP-021, SOP-003 + quiz

**Tab 4 Complaint:** Paste "Vial with black particles lot A123" -> Should classify Major/Critical, reportable

**Tab 5 Audit:** Select FDA Pre-Approval -> Should list open deviations, readiness score

### 7. Check Langfuse Traces

Open http://localhost:3000 -> Traces

Every agent call creates trace: query -> retrieve tool -> LLM -> Pydantic validation. You can score citation accuracy there.

## Why Qwen2.5:7B works for these 5

- Context window 32k enough for 5 retrieved SOP chunks
- Good at classification and extraction
- Pydantic AI `output_type` forces structured JSON, so even 7B stays on track with retries=2
- DSPy optimization not needed but included for future

## Troubleshooting

**ModuleNotFoundError: opentelemetry._events**
Fixed in requirements.txt - we pin opentelemetry==1.32.0

**Ollama model not found**
Run `docker exec -it <ollama-container> ollama pull qwen2.5:7b-instruct`

**Qdrant empty**
Run ingestion from sidebar

**Langfuse no traces**
Check .env keys set, and app logs: `docker compose logs app`

**App cannot connect to Ollama**
Inside docker use http://ollama:11434/v1, outside docker use http://localhost:11434/v1. Compose file sets correct internal URL.

## Production Next Steps

- Replace sample_data/trackwise/*.csv with real Salesforce SOQL pull from TrackWise Digital
- Replace sample_data/sops/*.pdf with bulk export from TrackWise Documents
- Add RBAC: filter by site from user token
- Upgrade to qwen2.5:14b or 32b for Change Control and Investigation agents (Top 9 #6-9)

## Structure

```
.
├── docker-compose.yml
├── .env.example
├── sample_data/
│   ├── sops/ (5 PDFs)
│   └── trackwise/ (deviations.csv, complaints.csv, training_matrix.csv)
└── app/
    ├── Dockerfile
    ├── requirements.txt
    ├── main.py (Streamlit 5 tabs)
    ├── agents/ (5 agents)
    ├── tools/ (vector, trackwise, langfuse_tracer)
    └── ingestion/ (pipeline.py)
```
