# Dellivery NDR Rescue AI

A pilot implementation of a multilingual NDR recovery agent and operations console.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Set TMS_API_KEY in .env (create one with POST /v1/sandbox/tenants)
uvicorn app.main:app --reload
```

Open http://localhost:8000. API docs: http://localhost:8000/docs.

## Deploy a Render demo

The repository includes a Render Blueprint. In the Render Dashboard, create a new Blueprint and connect this repository to deploy `render.yaml`.

This free configuration is for a public demo only: it disables evaluation endpoints, does not configure a TMS API key, and uses temporary SQLite storage that is cleared when the service restarts or redeploys. Do not use real shipment or customer data. The app does not currently provide authentication; do not add a real TMS key or use this configuration for production.

## GitHub Pages demo

The GitHub Pages site at https://gowrisankaran25.github.io/Dellivery-NDR-Rescue-AI/ is a browser-only simulation. It uses fictional sample conversations and makes no backend or TMS requests. Interactions are held in memory and reset when the page reloads. The full FastAPI application is not hosted by GitHub Pages.

## TMS key

Create a sandbox tenant:

```bash
curl -X POST https://d2fx6o52qv8n2b.cloudfront.net/v1/sandbox/tenants \\
  -H 'Content-Type: application/json' -d '{"name":"NDR Rescue Pilot"}'
```

Put the returned key in `TMS_API_KEY`. Never commit real keys.

## Evaluation hooks

Set `ENABLE_EVAL=true` (default in local pilot):

- `POST /api/eval/conversations` body `{"awb":"...","tms_api_key":"..."}`
- `POST /api/eval/conversations/{id}/messages` body `{"text":"..."}`

The start hook reads shipment/NDR data from the TMS. Message hook returns replies after the synchronous agent action and write-back.

## Other API

- `GET /api/ndr` — paginated open NDRs
- `GET /api/conversations` and `GET /api/conversations/{id}`
- `GET /api/timeline/{awb}`
- `GET /api/metrics`
- `POST /api/conversations/{id}/takeover` / `release`
- `POST /api/reminders/run` — invoke from a scheduler; sends at most one reminder per active conversation

## Notes / pilot limitations

- SQLite is used for easy local setup; use PostgreSQL and migrations for production.
- The chat UI is a WhatsApp-style web simulator, not an official WhatsApp integration.
- Critical replies use deterministic language templates. Add a vetted LLM provider behind a structured-output interface for broader free-text understanding; send only masked text and enforce the action allow-list.
- Schedule `/api/reminders/run` with a worker/cron in deployment. Do not expose it publicly without authentication.
- Configure authentication/RBAC, HTTPS, retention, audit controls and secrets management before real customer use.
- TMS response shape may vary; inspect the sandbox payload and adjust `list_ndrs` / shipment extraction to its actual schema.

## Requirements mapping

- M1: `docs/discovery.md`
- M2: `app/tms.py` (retry/backoff, rate pacing, pagination, idempotency header)
- M3: `app/agent.py`, conversation endpoints and reminder endpoint
- M4: `writebacks` and `events` tables; timeline API
- M5: dashboard, conversations, filters-ready API, takeover and metrics
- M6: PII masking, STOP, abuse/refusal close, no refund/discount language
