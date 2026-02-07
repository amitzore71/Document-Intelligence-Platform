import os
import shutil
from pathlib import Path
from typing import Any, List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.dependencies import get_ingestion_service
from app.models.schemas import IngestRequest, IngestResponse, IngestStatusResponse
from app.services.ingestion_service import IngestionService

router = APIRouter(prefix="/v1", tags=["ingestion"])


@router.post("/upload", response_model=IngestResponse)
def upload_and_ingest(
    file: UploadFile = File(...),
    service: IngestionService = Depends(get_ingestion_service),
) -> IngestResponse:
    upload_dir = Path("uploads")
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    file_path = upload_dir / file.filename
    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    request = IngestRequest(
        source_uri=str(file_path.absolute()),
        doc_type="auto",
        metadata={"original_filename": file.filename}
    )
    
    status = service.ingest(request)
    return IngestResponse(
        job_id=status.job_id,
        document_id=status.document_id,
        status=status.status,
        vector_upsert_status=status.stage,
    )


@router.get("/documents", response_model=List[dict[str, Any]])
def list_documents(
    limit: int = 100,
    service: IngestionService = Depends(get_ingestion_service),
) -> List[dict[str, Any]]:
    return service.list_documents(limit)


@router.post("/ingest", response_model=IngestResponse)
def ingest_document(
    request: IngestRequest,
    service: IngestionService = Depends(get_ingestion_service),
) -> IngestResponse:
    status = service.ingest(request)
    return IngestResponse(
        job_id=status.job_id,
        document_id=status.document_id,
        status=status.status,
        vector_upsert_status=status.stage,
    )


@router.get("/ingest/{job_id}", response_model=IngestStatusResponse)
def ingestion_status(
    job_id: str,
    service: IngestionService = Depends(get_ingestion_service),
) -> IngestStatusResponse:
    try:
        return service.get_job_status(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc