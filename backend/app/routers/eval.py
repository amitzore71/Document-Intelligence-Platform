from datetime import date

from fastapi import APIRouter, Depends

from app.dependencies import get_eval_service
from app.models.schemas import EvalMetricsResponse
from app.services.eval_service import EvalService

router = APIRouter(prefix="/v1", tags=["eval"])


@router.get("/eval/metrics", response_model=EvalMetricsResponse)
def eval_metrics(
    start_date: date | None = None,
    end_date: date | None = None,
    service: EvalService = Depends(get_eval_service),
) -> EvalMetricsResponse:
    return service.metrics(start_date=start_date, end_date=end_date)