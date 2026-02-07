from __future__ import annotations

from typing import Any
from uuid import uuid4

from app.models.schemas import DocumentChunk


class ChunkingService:
    def __init__(self, max_chunk_tokens: int, chunk_overlap_tokens: int) -> None:
        self._max_chunk_tokens = max_chunk_tokens
        self._chunk_overlap_tokens = chunk_overlap_tokens

    def chunk_text(
        self,
        document_id: str,
        source_uri: str,
        text: str,
        metadata: dict[str, Any],
        rbac_tags: list[str],
    ) -> list[DocumentChunk]:
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        if not paragraphs:
            paragraphs = [text.strip()]

        chunks: list[DocumentChunk] = []
        current_words: list[str] = []
        section = "body"

        for paragraph in paragraphs:
            if paragraph.startswith("#"):
                section = paragraph.lstrip("# ").strip() or section

            words = paragraph.split()
            if len(words) > self._max_chunk_tokens:
                if current_words:
                    chunks.append(
                        self._build_chunk(
                            document_id=document_id,
                            source_uri=source_uri,
                            words=current_words,
                            metadata=metadata,
                            section=section,
                            rbac_tags=rbac_tags,
                        )
                    )
                    current_words = []

                start = 0
                step = max(1, self._max_chunk_tokens - self._chunk_overlap_tokens)
                while start < len(words):
                    window = words[start : start + self._max_chunk_tokens]
                    if not window:
                        break
                    chunks.append(
                        self._build_chunk(
                            document_id=document_id,
                            source_uri=source_uri,
                            words=window,
                            metadata=metadata,
                            section=section,
                            rbac_tags=rbac_tags,
                        )
                    )
                    start += step
                continue

            if len(current_words) + len(words) > self._max_chunk_tokens and current_words:
                chunks.append(
                    self._build_chunk(
                        document_id=document_id,
                        source_uri=source_uri,
                        words=current_words,
                        metadata=metadata,
                        section=section,
                        rbac_tags=rbac_tags,
                    )
                )
                overlap = current_words[-self._chunk_overlap_tokens :] if self._chunk_overlap_tokens > 0 else []
                current_words = overlap.copy()

            current_words.extend(words)

        if current_words:
            chunks.append(
                self._build_chunk(
                    document_id=document_id,
                    source_uri=source_uri,
                    words=current_words,
                    metadata=metadata,
                    section=section,
                    rbac_tags=rbac_tags,
                )
            )

        return chunks

    def _build_chunk(
        self,
        document_id: str,
        source_uri: str,
        words: list[str],
        metadata: dict[str, Any],
        section: str,
        rbac_tags: list[str],
    ) -> DocumentChunk:
        local_meta = dict(metadata)
        local_meta["section"] = section
        local_meta["token_estimate"] = len(words)

        return DocumentChunk(
            chunk_id=str(uuid4()),
            document_id=document_id,
            source_uri=source_uri,
            text=" ".join(words),
            metadata=local_meta,
            rbac_tags=rbac_tags,
        )
