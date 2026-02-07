from app.services.chunking_service import ChunkingService


def test_chunking_creates_multiple_chunks() -> None:
    service = ChunkingService(max_chunk_tokens=10, chunk_overlap_tokens=2)
    text = " ".join([f"w{i}" for i in range(35)])

    chunks = service.chunk_text(
        document_id="doc-1",
        source_uri="gs://bucket/file.pdf",
        text=text,
        metadata={},
        rbac_tags=["public"],
    )

    assert len(chunks) >= 3
    assert all(chunk.chunk_id for chunk in chunks)
    assert all(chunk.metadata.get("token_estimate") for chunk in chunks)