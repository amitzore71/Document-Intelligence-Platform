from __future__ import annotations

import csv
import io
import logging
import mimetypes
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from docx import Document
from google.cloud import documentai, storage
from pypdf import PdfReader

logger = logging.getLogger(__name__)


@dataclass
class ParsedDocument:
    text: str
    metadata: dict[str, Any]


class DocumentAIService:
    def __init__(self, project_id: str, location: str, processor_id: str) -> None:
        self._project_id = project_id
        self._location = location
        self._processor_id = processor_id
        self._storage_client = storage.Client(project=project_id) if project_id else None

    def parse(self, source_uri: str, doc_type: str) -> ParsedDocument:
        content, mime_type = self._load_content(source_uri, doc_type)
        if not content:
            return ParsedDocument(text="", metadata={"parser": "empty"})

        if doc_type == "csv" or mime_type == "text/csv":
            text = self._parse_csv(content)
            return ParsedDocument(text=text, metadata={"parser": "csv"})

        if (
            doc_type == "docx"
            or mime_type
            == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ):
            text = self._parse_docx(content)
            return ParsedDocument(text=text, metadata={"parser": "docx"})

        if self._project_id and self._processor_id:
            try:
                text = self._parse_with_document_ai(content=content, mime_type=mime_type)
                if text:
                    return ParsedDocument(text=text, metadata={"parser": "document_ai"})
            except Exception as exc:
                logger.warning("Document AI parsing failed, falling back: %s", exc)

        if mime_type == "application/pdf" or doc_type == "pdf":
            text = self._parse_pdf(content)
            return ParsedDocument(text=text, metadata={"parser": "pdf_fallback"})

        return ParsedDocument(
            text=content.decode("utf-8", errors="ignore"),
            metadata={"parser": "text_fallback"},
        )

    def _load_content(self, source_uri: str, doc_type: str) -> tuple[bytes, str]:
        if source_uri.startswith("gs://"):
            if not self._storage_client:
                raise RuntimeError("GOOGLE_CLOUD_PROJECT is required for GCS sources")
            bucket_name, blob_name = self._split_gs_uri(source_uri)
            blob = self._storage_client.bucket(bucket_name).blob(blob_name)
            content = blob.download_as_bytes()
            mime_type = blob.content_type or self._guess_mime(source_uri, doc_type)
            return content, mime_type

        path = Path(source_uri)
        content = path.read_bytes()
        return content, self._guess_mime(source_uri, doc_type)

    def _parse_with_document_ai(self, content: bytes, mime_type: str) -> str:
        client = documentai.DocumentProcessorServiceClient()
        name = client.processor_path(
            project=self._project_id,
            location=self._location,
            processor=self._processor_id,
        )
        raw_document = documentai.RawDocument(content=content, mime_type=mime_type)
        request = documentai.ProcessRequest(name=name, raw_document=raw_document)
        result = client.process_document(request=request)
        return result.document.text or ""

    def _parse_pdf(self, content: bytes) -> str:
        reader = PdfReader(io.BytesIO(content))
        parts: list[str] = []
        for page in reader.pages:
            parts.append(page.extract_text() or "")
        return "\n".join(parts)

    def _parse_csv(self, content: bytes) -> str:
        stream = io.StringIO(content.decode("utf-8", errors="ignore"))
        reader = csv.reader(stream)
        rows = [" | ".join(row) for row in reader]
        return "\n".join(rows)

    def _parse_docx(self, content: bytes) -> str:
        doc = Document(io.BytesIO(content))
        paragraphs = [paragraph.text for paragraph in doc.paragraphs if paragraph.text]
        return "\n".join(paragraphs)

    def _guess_mime(self, source_uri: str, doc_type: str) -> str:
        if doc_type == "pdf":
            return "application/pdf"
        if doc_type == "docx":
            return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        if doc_type == "csv":
            return "text/csv"
        mime_type, _ = mimetypes.guess_type(source_uri)
        return mime_type or "application/octet-stream"

    def _split_gs_uri(self, uri: str) -> tuple[str, str]:
        stripped = uri.replace("gs://", "", 1)
        bucket_name, blob_name = stripped.split("/", 1)
        return bucket_name, blob_name
