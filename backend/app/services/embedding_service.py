from __future__ import annotations

import hashlib
from typing import Sequence

import vertexai
from vertexai.language_models import TextEmbeddingModel


class EmbeddingService:
    def __init__(self, project_id: str, region: str, model_name: str, use_mock_embeddings: bool) -> None:
        self._project_id = project_id
        self._region = region
        self._model_name = model_name
        self._use_mock_embeddings = use_mock_embeddings
        self._model: TextEmbeddingModel | None = None

    def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        if self._use_mock_embeddings or not self._project_id:
            return [self._hash_embedding(text) for text in texts]

        try:
            model = self._get_model()
            embeddings = model.get_embeddings(list(texts))
            return [list(item.values) for item in embeddings]
        except Exception:
            return [self._hash_embedding(text) for text in texts]

    def _get_model(self) -> TextEmbeddingModel:
        if self._model is None:
            vertexai.init(project=self._project_id, location=self._region)
            self._model = TextEmbeddingModel.from_pretrained(self._model_name)
        return self._model

    def _hash_embedding(self, text: str, dim: int = 256) -> list[float]:
        seed = hashlib.sha256(text.encode("utf-8")).digest()
        values: list[float] = []
        while len(values) < dim:
            for byte in seed:
                values.append((byte / 255.0) * 2.0 - 1.0)
                if len(values) == dim:
                    break
            seed = hashlib.sha256(seed).digest()
        return values