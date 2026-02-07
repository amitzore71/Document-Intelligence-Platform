from fastapi import APIRouter, Depends

from app.dependencies import get_rag_service
from app.models.schemas import RagQueryRequest, RagQueryResponse
from app.services.rag_service import RagService

router = APIRouter(prefix="/v1", tags=["rag"])


@router.post("/rag/query", response_model=RagQueryResponse)
async def rag_query(
    request: RagQueryRequest,
    service: RagService = Depends(get_rag_service),
) -> RagQueryResponse:
    return await service.query(request)