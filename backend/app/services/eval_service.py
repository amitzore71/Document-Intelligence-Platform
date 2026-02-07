from __future__ import annotations

from datetime import date, timedelta

from app.models.schemas import EvalMetricsResponse
from app.services.bigquery_service import BigQueryService


class EvalService:
    def __init__(self, bigquery_service: BigQueryService) -> None:
        self._bigquery_service = bigquery_service

    def metrics(self, start_date: date | None, end_date: date | None) -> EvalMetricsResponse:
        effective_end = end_date or date.today()
        effective_start = start_date or (effective_end - timedelta(days=7))

        metrics = self._bigquery_service.eval_metrics(effective_start, effective_end)
        return EvalMetricsResponse(
            start_date=effective_start,
            end_date=effective_end,
            **metrics,
        )