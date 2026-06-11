# AquaGuard

**Predict water shortages before communities are affected — and recommend intervention plans grounded in live data.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

| | |
|---|---|
| **Hackathon** | [Google Cloud Rapid Agent Hackathon](https://googlecloudplatform.devpost.com/) |
| **Partner track** | **Fivetran** |
| **Live demo** | https://aquaguard-2f6zkfuwfq-uc.a.run.app |
| **Demo video** | _Add your ~3 minute video URL before Devpost submission_ |

---

## Problem

Cities often discover water shortages only after reservoir levels become critically low. Decision makers have reservoir, weather, consumption, and population data — but it is fragmented and rarely analyzed together in time to act.

**AquaGuard** helps governments and utilities:

1. Detect cities at risk **before** shortages hit residents
2. Explain **why** a city is stressed (storage, rainfall, consumption)
3. Recommend **interventions** with expected savings and population impact
4. Verify **data pipeline health** so analysis is based on fresh data

---

## How This Meets the Hackathon Requirements

| Requirement | How AquaGuard delivers |
|-------------|------------------------|
| **Move beyond chat** | Agent calls MCP tools — it does not answer from memory alone |
| **Multi-step mission** | Freshness check → BigQuery analysis → risk explanation → intervention report |
| **Partner MCP (Fivetran)** | Official [Fivetran MCP](https://github.com/fivetran/fivetran-mcp) for connector status, sync state, and on-demand syncs |
| **Google agent stack** | Built with [Google ADK](https://google.github.io/adk-docs/) (`LlmAgent`) and **Gemini** |
| **Polished UI** | Custom Streamlit app (`app.py`) for judges and demo video |
| **Real-world challenge** | Proactive water-risk planning for cities and utilities |
| **User oversight** | Agent confirms before triggering Fivetran syncs; all numbers come from tool results |

---

## Architecture

```
Google Sheets (source data)
        │
        ▼
   Fivetran Connector
        │
        ▼
     BigQuery
   (cities, metrics, risk views)
        │
        ▼
  AquaGuard Agent (Google ADK + Gemini)
        │
        ├── BigQuery MCP  → risk analysis & interventions
        └── Fivetran MCP → pipeline ops & data freshness
        │
        ▼
   Streamlit UI (app.py) + optional ADK dev UI
```

### Agent workflow

```
User query
    │
    ▼
① Fivetran MCP — list connections, check last sync, optional sync
    │
    ▼
② BigQuery MCP — query city_risk_analysis / city_interventions
    │
    ▼
③ Gemini — explain contributing factors (storage, rainfall, consumption)
    │
    ▼
④ Structured report — risk level, population, interventions, next steps
```

---

## MCP Integration

AquaGuard uses **two MCP servers**. The hackathon partner requirement is satisfied by **Fivetran MCP**; BigQuery MCP provides grounded analytics on Google Cloud.

### Fivetran MCP (partner track)

| Agent tool | MCP operation | Purpose |
|------------|---------------|---------|
| `fivetran_list_connections` | `list_connections` | Find Google Sheets → BigQuery connector |
| `fivetran_get_connection_details` | `get_connection_details` | Status, schedule, last successful sync |
| `fivetran_get_connection_state` | `get_connection_state` | Per-table sync state |
| `fivetran_sync_connection` | `sync_connection` | Trigger on-demand sync (user confirmation required) |
| `fivetran_list_destinations` | `list_destinations` | BigQuery destination metadata |

- **Server:** [fivetran/fivetran-mcp](https://github.com/fivetran/fivetran-mcp) (stdio via `uvx` or pip)
- **Transport:** `StdioConnectionParams` through ADK `McpToolset`
- **Why it matters:** Risk scores are only useful if the underlying pipeline is healthy. Fivetran MCP gives the agent operational intelligence — not just analytics.

### BigQuery MCP (Google Cloud)

| Agent tool | MCP operation | Purpose |
|------------|---------------|---------|
| `bigquery_execute_sql_readonly` | `execute_sql_readonly` | Read-only GoogleSQL on risk views |

- **Server:** Google managed remote MCP at `https://bigquery.googleapis.com/mcp`
- **Transport:** `StreamableHTTPConnectionParams` with Application Default Credentials
- **Views used:** `{project}.{dataset}.city_risk_analysis`, `city_interventions`

Tool wrappers in `agent_tools.py` auto-inject `projectId` and Fivetran `schema_file` parameters so the model only passes business logic (SQL, connection IDs).

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| Agent framework | [Google ADK](https://google.github.io/adk-docs/) (`google-adk`) |
| Model | Gemini (`gemini-2.5-flash`, configurable via `AQUAGUARD_MODEL`) |
| Partner integration | Fivetran MCP |
| Analytics | BigQuery + BigQuery MCP |
| Data pipeline | Fivetran (Google Sheets → BigQuery) |
| Runtime | Python 3.10+ |

---

## Prerequisites

- **Python 3.10+** (required for MCP)
- **Google Cloud project** with BigQuery dataset and AquaGuard views/tables
- **Gemini API key** ([Google AI Studio](https://aistudio.google.com/apikey))
- **Fivetran API key + secret** ([Fivetran API config](https://fivetran.com/dashboard/user/api-config))
- **gcloud CLI** with Application Default Credentials:

  ```bash
  gcloud auth application-default login
  gcloud beta services mcp enable bigquery.googleapis.com --project=YOUR_PROJECT_ID
  ```

- **uv** (recommended for Fivetran MCP) or pip-installed `fivetran-mcp`

---

## Quick Start (for judges)

### 1. Clone and configure

```bash
git clone https://github.com/YOUR_USERNAME/AquaGaurd.git
cd AquaGaurd

python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env with your GOOGLE_API_KEY, GOOGLE_CLOUD_PROJECT, FIVETRAN_* keys
```

### 2. Run the Streamlit UI (recommended)

From the **parent** directory of this repo (so the `AquaGaurd` package resolves correctly):

```bash
cd ..                    # parent of the AquaGaurd folder
source AquaGaurd/.venv/bin/activate
pip install -r AquaGaurd/requirements.txt
streamlit run AquaGaurd/app.py
```

Open **http://localhost:8501** — chat UI with sample prompts and tool-call visibility.

### 2b. Run ADK dev UI (optional, for debugging)

```bash
cd ..
adk web . --port 8000
```

Open **http://127.0.0.1:8000**, select **AquaGaurd**, and start a new session.

### 3. Try these prompts

| Prompt | What you should see |
|--------|---------------------|
| `Analyze Chennai` | Fivetran freshness check → BigQuery risk query → interventions |
| `Which city is at highest risk?` | Ranked query on `city_risk_analysis` |
| `Compare Chennai and Jaipur` | Side-by-side comparison from BigQuery |
| `Verify data freshness and analyze Hyderabad` | Fivetran tools first, then full report |
| `Show intervention plan for Bengaluru` | Rows from `city_interventions` |

In the Streamlit UI, expand **Tools invoked** under each reply to see Fivetran and BigQuery MCP calls.

---

## Deploy to Cloud Run (hosted demo)

Deploy the **Streamlit UI** (`app.py`) as a public Cloud Run service for judges.

### One-time GCP setup

Replace `YOUR_PROJECT_ID` with your GCP project (e.g. `acquagaurd`).

```bash
export PROJECT_ID=YOUR_PROJECT_ID
export REGION=us-central1

gcloud config set project $PROJECT_ID

# Enable required APIs
gcloud services enable \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  secretmanager.googleapis.com \
  bigquery.googleapis.com

gcloud beta services mcp enable bigquery.googleapis.com --project=$PROJECT_ID

# Cloud Build permission (required for adk deploy)
PROJECT_NUMBER=$(gcloud projects describe $PROJECT_ID --format='value(projectNumber)')
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
  --role="roles/cloudbuild.builds.builder"

# Store secrets (paste values when prompted — do NOT commit these)
printf '%s' 'YOUR_GEMINI_API_KEY' | gcloud secrets create GOOGLE_API_KEY --data-file=- --project=$PROJECT_ID 2>/dev/null || \
  printf '%s' 'YOUR_GEMINI_API_KEY' | gcloud secrets versions add GOOGLE_API_KEY --data-file=- --project=$PROJECT_ID

printf '%s' 'YOUR_FIVETRAN_KEY' | gcloud secrets create FIVETRAN_API_KEY --data-file=- --project=$PROJECT_ID 2>/dev/null || \
  printf '%s' 'YOUR_FIVETRAN_KEY' | gcloud secrets versions add FIVETRAN_API_KEY --data-file=- --project=$PROJECT_ID

printf '%s' 'YOUR_FIVETRAN_SECRET' | gcloud secrets create FIVETRAN_API_SECRET --data-file=- --project=$PROJECT_ID 2>/dev/null || \
  printf '%s' 'YOUR_FIVETRAN_SECRET' | gcloud secrets versions add FIVETRAN_API_SECRET --data-file=- --project=$PROJECT_ID

# Let Cloud Run read secrets
RUN_SA="${PROJECT_NUMBER}-compute@developer.gserviceaccount.com"
for SECRET in GOOGLE_API_KEY FIVETRAN_API_KEY FIVETRAN_API_SECRET; do
  gcloud secrets add-iam-policy-binding $SECRET \
    --member="serviceAccount:${RUN_SA}" \
    --role="roles/secretmanager.secretAccessor" \
    --project=$PROJECT_ID
done

# BigQuery access for the default Cloud Run service account
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:${RUN_SA}" \
  --role="roles/bigquery.user"
```

### Deploy

From the `AquaGaurd` folder (secrets must exist from the setup above):

```bash
cd AquaGaurd
export GOOGLE_CLOUD_PROJECT=YOUR_PROJECT_ID
export GOOGLE_CLOUD_LOCATION=us-central1
./deploy.sh
```

This builds the `Dockerfile` via Cloud Build and deploys Streamlit on port 8080 with `--allow-unauthenticated`.

### Get your public URL

```bash
gcloud run services describe aquaguard \
  --region=$GOOGLE_CLOUD_LOCATION \
  --format='value(status.url)'
```

Paste that URL into this README and your Devpost submission.

### Notes

- **`app.py`** wraps `root_agent` from `agent.py` via ADK `InMemoryRunner` — same MCP tools, cleaner UI.
- **Fivetran MCP** runs inside the container via the pip-installed `fivetran-mcp` package.
- **BigQuery MCP** uses the Cloud Run service account — no extra credentials file needed.
- Do **not** bake `.env` into the image; use Secret Manager as shown above.
- First deploy takes ~5–10 minutes (Cloud Build + container push).

---

## Environment Variables

Copy `.env.example` to `.env`:

| Variable | Required | Description |
|----------|----------|-------------|
| `GOOGLE_API_KEY` | Yes | Gemini API key for ADK |
| `GOOGLE_GENAI_USE_VERTEXAI` | Yes | Set `0` for AI Studio API key mode |
| `GOOGLE_CLOUD_PROJECT` | Yes | GCP project with BigQuery data |
| `BIGQUERY_DATASET` | Yes | Dataset name (default: `google_sheets`) |
| `FIVETRAN_API_KEY` | Yes | Fivetran API key |
| `FIVETRAN_API_SECRET` | Yes | Fivetran API secret |
| `FIVETRAN_ALLOW_WRITES` | No | Allow sync triggers (default: `true`) |
| `ENABLE_FIVETRAN_MCP` | No | Set `false` to test BigQuery only |
| `AQUAGUARD_MODEL` | No | Override Gemini model |

Never commit `.env` — it is listed in `.gitignore`.

---

## BigQuery Data Model

Dataset: `{GOOGLE_CLOUD_PROJECT}.{BIGQUERY_DATASET}`

**Base tables:** `cities`, `reservoir_metrics`, `weather_metrics`, `water_consumption`, `intervention_library`

**Analytical views (used by the agent):**

| View | Key fields |
|------|------------|
| `city_risk_analysis` | `city_name`, `population`, `avg_storage`, `avg_rainfall`, `avg_consumption`, `risk_score`, `risk_level` |
| `city_interventions` | `city_name`, `risk_level`, `action`, `expected_savings_percent`, `population` |

**Risk formula:**

```
Risk Score = 50% Storage Risk + 30% Consumption Risk + 20% Rainfall Risk
```

| Level | Score |
|-------|-------|
| LOW | 0–39 |
| MEDIUM | 40–69 |
| HIGH | 70+ |

---

## Project Structure

```
AquaGaurd/
├── app.py             # Streamlit chat UI (public demo)
├── agent.py           # ADK LlmAgent definition (root_agent)
├── agent_tools.py     # Tool wrappers over MCP toolsets
├── tools.py           # BigQuery + Fivetran MCP connection factories
├── instruction.txt    # Agent system prompt (workflow & guardrails)
├── Dockerfile         # Cloud Run container
├── deploy.sh          # One-command Cloud Run deploy
├── requirements.txt
├── .env.example
├── LICENSE            # MIT
└── README.md
```

---

## Devpost Submission Checklist

Before submitting, complete these items:

- [ ] **Public GitHub repo** with this `LICENSE` visible in the repository About section
- [ ] **Hosted project URL** — deploy ADK/API (e.g. Cloud Run) and add the link here and on Devpost
- [ ] **~3 minute demo video** — show a live query with visible Fivetran + BigQuery tool calls
- [ ] **Select track:** Fivetran on the Devpost form
- [ ] Replace placeholder URLs at the top of this README

### Suggested demo video outline (~3 min)

1. **Problem** (20s) — reactive water management vs proactive planning
2. **Architecture** (30s) — Sheets → Fivetran → BigQuery → Agent + MCP
3. **Live demo** (90s) — _"Verify data freshness and analyze Chennai"_ with tool trace visible
4. **Impact** (30s) — population at risk, interventions, cost of waiting
5. **Closing** (10s) — one-line pitch

---

## Impact

AquaGuard enables **proactive** water management: planners see risk and recommended actions while there is still time to act — reducing emergency tanker costs, industrial disruption, and community harm from preventable shortages.

---

## License

This project is licensed under the [MIT License](LICENSE).

---

## Acknowledgments

Built for the **Google Cloud Rapid Agent Hackathon** — **Fivetran track**.

- [Google Agent Development Kit (ADK)](https://google.github.io/adk-docs/)
- [Fivetran MCP Server](https://github.com/fivetran/fivetran-mcp)
- [BigQuery MCP](https://cloud.google.com/bigquery/docs/use-bigquery-mcp)
