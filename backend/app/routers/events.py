from __future__ import annotations

import base64
import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.dependencies import get_ingestion_service
from app.models.schemas import IngestRequest
from app.services.ingestion_service import IngestionService

router = APIRouter(prefix="/v1/events", tags=["events"])


class PubSubMessage(BaseModel):
    data: str


class PubSubEnvelope(BaseModel):
    message: PubSubMessage


@router.post("/gcs")
def handle_gcs_event(
    envelope: PubSubEnvelope,
    service: IngestionService = Depends(get_ingestion_service),
) -> dict[str, str]:
    try:
        payload = json.loads(base64.b64decode(envelope.message.data).decode("utf-8"))
        bucket = payload["bucket"]
        name = payload["name"]
        source_uri = f"gs://{bucket}/{name}"

        request = IngestRequest(source_uri=source_uri, doc_type="auto", metadata={"event": "gcs"})
        status = service.ingest(request)
        return {"job_id": status.job_id, "status": status.status}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid Pub/Sub payload: {exc}") from exc