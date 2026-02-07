from __future__ import annotations

from app.models.schemas import FeedbackRequest, FeedbackResponse
from app.services.bigquery_service import BigQueryService


class FeedbackService:
    def __init__(self, bigquery_service: BigQueryService) -> None:
        self._bigquery_service = bigquery_service

    def create_feedback(self, request: FeedbackRequest) -> FeedbackResponse:
        response = FeedbackResponse()
        self._bigquery_service.save_feedback(response.feedback_id, request)
        return response