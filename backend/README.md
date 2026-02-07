# Backend (FastAPI)

GCP-first API for ingestion, RAG, extraction, feedback, and evaluation.

## Run locally

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and set values.
3. Place `service_account_key.json` in this folder (dev only).
4. Start server:
   ```bash
   uvicorn app.main:app --reload --port 8080
   ```

## Endpoints

- `POST /v1/ingest`
- `GET /v1/ingest/{job_id}`
- `POST /v1/rag/query`
- `POST /v1/extract`
- `POST /v1/feedback`
- `GET /v1/eval/metrics`
- `POST /v1/events/gcs`

## Notes

- Vertex Vector Search + BigQuery are used when configured.
- Memory fallbacks are enabled for local development.
- Do not commit `service_account_key.json`.