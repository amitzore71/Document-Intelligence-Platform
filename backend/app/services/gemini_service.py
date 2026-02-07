from __future__ import annotations

import json
import re

import vertexai
from vertexai.generative_models import GenerativeModel


class GeminiService:
    def __init__(self, project_id: str, region: str, model_name: str, use_mock_llm: bool) -> None:
        self._project_id = project_id
        self._region = region
        self._model_name = model_name
        self._use_mock_llm = use_mock_llm
        self._model: GenerativeModel | None = None

    def answer(self, question: str, context_blocks: list[str]) -> str:
        if self._use_mock_llm or not self._project_id:
            return self._mock_answer(question=question, context_blocks=context_blocks)

        prompt = (
            "You are an enterprise assistant. Answer only from the provided context. "
            "If evidence is missing, say so.\n\n"
            f"Question: {question}\n\n"
            "Context:\n"
            + "\n\n".join(context_blocks)
        )
        try:
            model = self._get_model()
            response = model.generate_content(prompt)
            text = getattr(response, "text", "")
            return text.strip() or self._mock_answer(question=question, context_blocks=context_blocks)
        except Exception:
            return self._mock_answer(question=question, context_blocks=context_blocks)

    def extract_json(self, text: str, schema: dict, strict: bool, repair_payload: str | None = None) -> str:
        if self._use_mock_llm or not self._project_id:
            return self._mock_extract(schema=schema)

        prompt = (
            "Return strict JSON only. Do not include markdown fences. "
            f"Schema: {json.dumps(schema)}\n\n"
            f"Document Text:\n{text[:12000]}\n\n"
        )
        if repair_payload:
            prompt += f"Previous invalid payload: {repair_payload}\nRepair it to match schema exactly."
        elif strict:
            prompt += "The JSON must validate against the schema."

        try:
            model = self._get_model()
            response = model.generate_content(prompt)
            raw = getattr(response, "text", "")
            return self._extract_json_block(raw)
        except Exception:
            return self._mock_extract(schema=schema)

    def _get_model(self) -> GenerativeModel:
        if self._model is None:
            vertexai.init(project=self._project_id, location=self._region)
            self._model = GenerativeModel(self._model_name)
        return self._model

    def _extract_json_block(self, raw: str) -> str:
        raw = raw.strip()
        if raw.startswith("{"):
            return raw
        match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        return match.group(0) if match else "{}"

    def _mock_answer(self, question: str, context_blocks: list[str]) -> str:
        if not context_blocks:
            return "I could not find grounded evidence in the indexed documents for this question."
        summary = " ".join(context_blocks)[:450]
        return f"Based on the indexed evidence: {summary}"

    def _mock_extract(self, schema: dict) -> str:
        properties = schema.get("properties", {})
        payload = {key: None for key in properties}
        return json.dumps(payload)