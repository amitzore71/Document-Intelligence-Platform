from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_extractor_service
from app.models.schemas import ExtractRequest, ExtractResponse
from app.services.extractor_service import ExtractorService

router = APIRouter(prefix="/v1", tags=["extract"])


@router.post("/extract", response_model=ExtractResponse)
def extract_structured(
    request: ExtractRequest,
    service: ExtractorService = Depends(get_extractor_service),
) -> ExtractResponse:
    try:
        return service.extract(request)
    except KeyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc