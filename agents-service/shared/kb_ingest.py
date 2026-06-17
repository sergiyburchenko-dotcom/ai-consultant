"""Knowledge base ingestion: load markdown/PDF, chunk, embed, store in ChromaDB."""
import asyncio
import hashlib
import os
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from shared.config import settings
from shared.embedding import embedding_service
from shared.logging import get_logger

logger = get_logger(__name__)


class KBDocument:
    """Single document with metadata."""

    def __init__(self, text: str, metadata: Dict[str, Any], doc_id: Optional[str] = None):
        self.text = text
        self.metadata = metadata
        self.doc_id = doc_id or hashlib.sha256(text.encode()).hexdigest()[:16]

    def to_dict(self):
        return {"id": self.doc_id, "text": self.text, "metadata": self.metadata}


class TextChunker:
    """Simple text chunker with overlap."""

    def __init__(self, chunk_size: int = 512, overlap: int = 50):
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk_text(self, text: str) -> List[str]:
        """Split text into overlapping chunks."""
        text = text.strip()
        if not text:
            return []
        if len(text) <= self.chunk_size:
            return [text]

        chunks = []
        start = 0
        while start < len(text):
            end = start + self.chunk_size
            chunk = text[start:end]

            # Try to break on sentence boundary
            if end < len(text):
                last_period = max(
                    chunk.rfind(". "),
                    chunk.rfind("! "),
                    chunk.rfind("? "),
                    chunk.rfind("\n"),
                )
                if last_period > self.chunk_size * 0.5:
                    chunk = chunk[: last_period + 1]
                    end = start + last_period + 1

            chunks.append(chunk.strip())
            start = end - self.overlap

        return [c for c in chunks if c]


class MarkdownLoader:
    """Load markdown files."""

    @staticmethod
    def load(path: Path) -> List[KBDocument]:
        try:
            text = path.read_text(encoding="utf-8")
        except Exception as e:
            logger.error("md_load_failed", path=str(path), error=str(e))
            return []

        # Strip markdown for cleaner chunks (basic)
        import re
        clean = re.sub(r"^#+ ", "", text, flags=re.MULTILINE)
        clean = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", clean)
        clean = re.sub(r"[*_`]+", "", clean)

        metadata = {
            "source": str(path),
            "filename": path.name,
            "type": "markdown",
            "size": len(text),
        }

        return [KBDocument(clean, metadata)]


class PDFLoader:
    """Load PDF files."""

    @staticmethod
    def load(path: Path) -> List[KBDocument]:
        try:
            import pypdf
            reader = pypdf.PdfReader(str(path))
            text = "\n\n".join([page.extract_text() for page in reader.pages])
        except ImportError:
            try:
                import pdfplumber
                with pdfplumber.open(str(path)) as pdf:
                    text = "\n\n".join([p.extract_text() or "" for p in pdf.pages])
            except ImportError:
                logger.error("pdf_loader_not_available", path=str(path))
                return []
        except Exception as e:
            logger.error("pdf_load_failed", path=str(path), error=str(e))
            return []

        metadata = {
            "source": str(path),
            "filename": path.name,
            "type": "pdf",
            "size": len(text),
        }

        return [KBDocument(text, metadata)]


class KBIngestor:
    """End-to-end KB ingestion pipeline."""

    def __init__(self):
        self.chunker = TextChunker(
            chunk_size=settings.RAG_CHUNK_SIZE,
            overlap=settings.RAG_CHUNK_OVERLAP,
        )

    async def ingest_directory(
        self,
        directory: str,
        collection: str,
        domain: Optional[str] = None,
        recursive: bool = True,
    ) -> int:
        """Ingest all documents from a directory into a ChromaDB collection."""
        path = Path(directory)
        if not path.exists():
            logger.error("ingest_dir_not_found", path=str(path))
            return 0

        documents: List[KBDocument] = []
        for file_path in path.rglob("*") if recursive else path.glob("*"):
            if not file_path.is_file():
                continue
            if file_path.suffix.lower() in (".md", ".markdown", ".txt"):
                documents.extend(MarkdownLoader.load(file_path))
            elif file_path.suffix.lower() == ".pdf":
                documents.extend(PDFLoader.load(file_path))

        logger.info("ingest_documents_loaded", count=len(documents), collection=collection)

        # Chunk
        chunks = []
        chunk_metadatas = []
        chunk_ids = []
        for doc in documents:
            for i, chunk in enumerate(self.chunker.chunk_text(doc.text)):
                chunks.append(chunk)
                chunk_metadatas.append({
                    **doc.metadata,
                    "chunk_index": i,
                    "domain": domain or collection,
                })
                chunk_ids.append(f"{doc.doc_id}_{i}")

        if not chunks:
            return 0

        # Embed (batched)
        batch_size = 32
        all_embeddings: List[List[float]] = []
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i: i + batch_size]
            embeddings = await embedding_service.embed_texts(batch)
            all_embeddings.extend(embeddings)

        # Store in ChromaDB
        import httpx
        async with httpx.AsyncClient(timeout=60.0) as client:
            base_url = f"http://{settings.CHROMA_HOST}:{settings.CHROMA_PORT}"

            # Create collection if it doesn't exist
            create_url = f"{base_url}/api/v1/collections"
            create_payload = {"name": collection, "get_or_create": True}
            create_resp = await client.post(create_url, json=create_payload)
            create_resp.raise_for_status()
            collection_id = create_resp.json()["id"]

            url = f"{base_url}/api/v1/collections/{collection_id}/add"
            r = await client.post(url, json={
                "ids": chunk_ids,
                "documents": chunks,
                "metadatas": chunk_metadatas,
                "embeddings": all_embeddings,
            })
            r.raise_for_status()

        logger.info(
            "ingest_completed",
            collection=collection,
            documents=len(documents),
            chunks=len(chunks),
        )
        return len(chunks)


async def main():
    """CLI: ingest from default data directories."""
    from shared.config import settings as s

    ingestor = KBIngestor()

    base = Path("/app/data/kb")
    if not base.exists():
        base = Path("./data/kb")

    if not base.exists():
        logger.warning("kb_data_dir_not_found", path=str(base))
        return

    for domain_dir in base.iterdir():
        if not domain_dir.is_dir():
            continue
        domain = domain_dir.name
        collection = f"kb_{domain}"
        count = await ingestor.ingest_directory(str(domain_dir), collection, domain=domain)
        print(f"✓ {domain}: {count} chunks ingested into {collection}")


if __name__ == "__main__":
    from shared.logging import configure_logging
    configure_logging("INFO", "console")
    asyncio.run(main())
