# Специфікація: Knowledge Base та Vector Database

## 📋 Зміст

1. [Огляд](#огляд)
2. [Архітектура Knowledge Base](#архітектура-knowledge-base)
3. [Embedding Model (BGE-M3)](#embedding-model-bge-m3)
4. [Vector Database (ChromaDB)](#vector-database-chromadb)
5. [RAG Pipeline](#rag-pipeline)
6. [Data Schema](#data-schema)
7. [Ingestion Pipeline](#ingestion-pipeline)
8. [Retrieval Engine](#retrieval-engine)
9. [Hybrid Search](#hybrid-search)
10. [Код реалізації](#код-реалізації)
11. [MCP Server Interface](#mcp-server-interface)

---

## 🎯 Огляд

Knowledge Base - це основа для RAG (Retrieval-Augmented Generation). Забезпечує:
- Семантичний пошук по документах університету
- Структуровані дані (факультети, спеціальності, тощо)
- Витягування релевантного контексту для LLM
- Hybrid search (vector + keyword)

### Технології

| Component | Технологія | Версія | Призначення |
|-----------|-----------|--------|-------------|
| **Vector DB** | ChromaDB | 0.4+ | Зберігання embeddings |
| **Embeddings** | BGE-M3 | Latest | Багатомовні embeddings (100+ мов) |
| **Structured DB** | PostgreSQL | 15+ | Структуровані дані |
| **Document Storage** | Markdown files | - | Source documents |
| **Search** | Hybrid (BM25 + vector) | - | Комбінований пошук |
| **Reranker** | BGE-reranker | Latest | Покращення результатів |

### Структура Knowledge Base

```
knowledge/
├── data/                              # Source documents (Markdown)
│   ├── faculties/
│   │   ├── computer-science.md
│   │   ├── economics.md
│   │   ├── physics.md
│   │   └── ...
│   ├── admission/
│   │   ├── requirements.md
│   │   ├── specialties.md
│   │   ├── deadlines.md
│   │   └── scoring.md
│   ├── career/
│   │   ├── career-paths.md
│   │   ├── partners.md
│   │   └── alumni.md
│   ├── documents/
│   │   ├── required-docs.md
│   │   ├── templates.md
│   │   └── submission.md
│   ├── general/
│   │   ├── history.md
│   │   ├── mission.md
│   │   └── contacts.md
│   └── faq.md
├── ingestion.py                       # Build vector DB from markdown
├── retriever.py                       # Query vector DB
├── embeddings_service.py              # BGE-M3 wrapper
├── structured_queries.py              # PostgreSQL queries
├── reranker.py                        # BGE reranker
├── hybrid_search.py                   # Combined search
├── mcp_server.py                      # MCP protocol server
└── tests/
```

---

## 🏗️ Архітектура

```
┌──────────────────────────────────────────────────────────────────────────┐
│                    KNOWLEDGE BASE ARCHITECTURE                            │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  ┌────────────────────┐         ┌────────────────────┐                  │
│  │   Source Data      │         │   Structured DB    │                  │
│  │   (Markdown)       │         │   (PostgreSQL)     │                  │
│  │                    │         │                    │                  │
│  │  - faculties/      │         │  - specialties     │                  │
│  │  - admission/      │         │  - faculties       │                  │
│  │  - career/         │         │  - subjects        │                  │
│  │  - documents/      │         │  - rules           │                  │
│  │  - general/        │         │                    │                  │
│  │  - faq.md          │         │                    │                  │
│  └─────────┬──────────┘         └──────────┬─────────┘                  │
│            │                                │                             │
│            │ Ingestion                     │ Sync                         │
│            ▼                                ▼                             │
│  ┌────────────────────────────────────────────────────┐                 │
│  │         INGESTION PIPELINE                           │                 │
│  │  1. Load markdown                                   │                 │
│  │  2. Split into chunks (500-1000 tokens)             │                 │
│  │  3. Generate embeddings (BGE-M3)                    │                 │
│  │  4. Store in ChromaDB                              │                 │
│  └─────────────────────┬──────────────────────────────┘                 │
│                        │                                                  │
│                        ▼                                                  │
│  ┌────────────────────────────────────────────────────┐                 │
│  │              VECTOR DATABASE (ChromaDB)             │                 │
│  │                                                      │                 │
│  │  Collections:                                         │                 │
│  │  • university_faq                                     │                 │
│  │  • admission_rules                                    │                 │
│  │  • faculty_info                                       │                 │
│  │  • career_paths                                       │                 │
│  │  • documents_info                                     │                 │
│  │  • general_info                                       │                 │
│  │                                                      │                 │
│  │  Each document:                                       │                 │
│  │  {                                                   │                 │
│  │    id, content, embedding[1024],                     │                 │
│  │    metadata: {source, category, date, ...}          │                 │
│  │  }                                                   │                 │
│  └─────────────────────┬──────────────────────────────┘                 │
│                        │                                                  │
│                        │ Query                                           │
│                        ▼                                                  │
│  ┌────────────────────────────────────────────────────┐                 │
│  │              RETRIEVAL ENGINE                        │                 │
│  │                                                      │                 │
│  │  1. Query embedding (BGE-M3)                         │                 │
│  │  2. Vector search (top 20)                           │                 │
│  │  3. BM25 keyword search (top 20)                    │                 │
│  │  4. Hybrid combine (RRF)                             │                 │
│  │  5. Rerank (BGE-reranker) → top 5                   │                 │
│  │  6. Return formatted context                        │                 │
│  └────────────────────────────────────────────────────┘                 │
│                                                                           │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## 🧠 Embedding Model (BGE-M3)

### Чому BGE-M3?

| Перевага | Опис |
|----------|------|
| **Багатомовність** | Підтримує 100+ мов, включаючи українську |
| **Розмірність** | 1024 (компактно, швидко) |
| **Multi-Functionality** | Dense, sparse, multi-vector retrieval |
| **Довжина контексту** | До 8192 токенів |
| **State-of-the-art** | Топ результати на MTEB benchmark |
| **Open Source** | MIT License |

### Модель

```
Model: BAAI/bge-m3
Size: 2.3GB
VRAM: ~2GB
Dimensions: 1024
Max tokens: 8192
```

---

## 🗄️ Vector Database (ChromaDB)

### Чому ChromaDB?

| Перевага | Опис |
|----------|------|
| **Простота** | Embedded mode, zero-config |
| **Швидкість** | In-memory + persistent storage |
| **Metadata filtering** | SQL-like filters |
| **Embeddings built-in** | Optional auto-embeddings |
| **Open Source** | Apache 2.0 |
| **MCP Support** | Native MCP server |
| **Production ready** | Використовується в production |

### Архітектура ChromaDB

```
ChromaDB
├── Collections (тематичні групи)
│   ├── university_faq (загальні питання)
│   ├── admission_rules (правила вступу)
│   ├── faculty_info (інформація про факультети)
│   ├── career_paths (кар'єрні шляхи)
│   ├── documents_info (документи)
│   └── general_info (загальна інформація)
│
├── Documents
│   ├── id: "doc-uuid"
│   ├── content: "Текст чанка"
│   ├── embedding: [0.123, -0.456, ...] (1024-dim)
│   └── metadata: {
│       "source": "faculties/computer-science.md",
│       "category": "faculty",
│       "section": "Кафедри",
│       "date_updated": "2026-05-01"
│     }
│
└── Indexes
    ├── HNSW (для vector search)
    └── BTree (для metadata filters)
```

---

## 🔄 RAG Pipeline

### Повний Flow

```
User Question: "Які спеціальності на факультеті інформатики?"
                    │
                    ▼
         ┌──────────────────────┐
         │  1. Query Embedding  │  BGE-M3 → vector[1024]
         └──────────┬───────────┘
                    │
                    ▼
         ┌──────────────────────┐
         │  2. Vector Search    │  Top 20 candidates
         │     (ChromaDB)       │  Cosine similarity
         └──────────┬───────────┘
                    │
                    ▼
         ┌──────────────────────┐
         │  3. BM25 Search      │  Top 20 candidates
         │   (Keyword match)    │  TF-IDF
         └──────────┬───────────┘
                    │
                    ▼
         ┌──────────────────────┐
         │  4. Hybrid Combine   │  RRF (Reciprocal Rank Fusion)
         │                      │  → Top 30 unique
         └──────────┬───────────┘
                    │
                    ▼
         ┌──────────────────────┐
         │  5. Reranking        │  BGE-reranker-large
         │                      │  → Top 5 most relevant
         └──────────┬───────────┘
                    │
                    ▼
         ┌──────────────────────┐
         │  6. Format Context   │  Markdown formatted
         └──────────┬───────────┘
                    │
                    ▼
         ┌──────────────────────┐
         │  7. LLM Generation   │  GPT → Answer
         └──────────────────────┘
```

---

## 📊 Data Schema

### Vector Database Collections

#### Collection: `university_faq`

```python
{
  "collection_name": "university_faq",
  "description": "Загальні питання про університет",
  "metadata_schema": {
    "source": "str",          # Шлях до файлу
    "category": "str",        # "general", "contacts", "history"
    "question": "str",        # Оригінальне питання (якщо є)
    "tags": "list[str]"       # Теги для фільтрації
  }
}
```

#### Collection: `admission_rules`

```python
{
  "collection_name": "admission_rules",
  "description": "Правила та вимоги вступу",
  "metadata_schema": {
    "source": "str",
    "year": "int",           # 2026, 2025, ...
    "specialty_code": "str", # "121", "122", ...
    "category": "str",       # "requirements", "scoring", "deadlines"
    "is_current": "bool"     # Чи актуальна інформація
  }
}
```

#### Collection: `faculty_info`

```python
{
  "collection_name": "faculty_info",
  "description": "Інформація про факультети",
  "metadata_schema": {
    "source": "str",
    "faculty_name": "str",   # "Факультет інформатики"
    "faculty_id": "int",     # 1, 2, 3, ...
    "category": "str",       # "description", "departments", "programs"
    "language": "str"        # "uk", "en"
  }
}
```

### PostgreSQL Schema

```sql
-- Faculties
CREATE TABLE faculties (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    short_name VARCHAR(50),
    dean_name VARCHAR(255),
    phone VARCHAR(20),
    email VARCHAR(100),
    description TEXT,
    website VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Specialties
CREATE TABLE specialties (
    id SERIAL PRIMARY KEY,
    code VARCHAR(20) UNIQUE NOT NULL,  -- "121", "122"
    name VARCHAR(255) NOT NULL,
    faculty_id INTEGER REFERENCES faculties(id),
    degree_level VARCHAR(20),  -- "bachelor", "master", "phd"
    duration_years INTEGER,
    description TEXT,
    passing_score_2025 NUMERIC(5,2),
    passing_score_2024 NUMERIC(5,2),
    is_active BOOLEAN DEFAULT TRUE
);

-- Subjects (for admission)
CREATE TABLE subjects (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    is_required BOOLEAN DEFAULT TRUE
);

-- Specialty-Subjects (many-to-many)
CREATE TABLE specialty_subjects (
    specialty_id INTEGER REFERENCES specialties(id),
    subject_id INTEGER REFERENCES subjects(id),
    coefficient NUMERIC(3,2),  -- 0.3, 0.5, etc.
    PRIMARY KEY (specialty_id, subject_id)
);

-- Admission Rules
CREATE TABLE admission_rules (
    id SERIAL PRIMARY KEY,
    year INTEGER NOT NULL,
    rule_type VARCHAR(50),  -- "deadline", "quota", "benefit"
    content TEXT NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    effective_date DATE,
    expiry_date DATE
);

-- Contacts
CREATE TABLE contacts (
    id SERIAL PRIMARY KEY,
    type VARCHAR(50),  -- "phone", "email", "address"
    value VARCHAR(255),
    description TEXT,
    is_primary BOOLEAN DEFAULT FALSE
);

-- Programs (curriculum)
CREATE TABLE programs (
    id SERIAL PRIMARY KEY,
    specialty_id INTEGER REFERENCES specialties(id),
    year_of_study INTEGER,
    subject_name VARCHAR(255),
    credits INTEGER,
    is_elective BOOLEAN DEFAULT FALSE
);
```

---

## 📥 Ingestion Pipeline

```python
# knowledge/ingestion.py
import os
import re
import uuid
from pathlib import Path
from typing import List, Dict
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
import logging

from config import settings

logger = logging.getLogger(__name__)


class KnowledgeIngestion:
    """
    Pipeline для завантаження документів в ChromaDB
    """
    
    def __init__(self):
        self.data_dir = Path(settings.KNOWLEDGE_DIR)
        
        # ChromaDB client
        self.chroma_client = chromadb.PersistentClient(
            path="./chroma_db",
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Embedding model
        self.embedding_model = SentenceTransformer(
            settings.EMBEDDING_MODEL,
            device="cuda" if settings.USE_GPU else "cpu"
        )
    
    async def initialize(self):
        """Ініціалізувати collections"""
        collections_config = {
            "university_faq": "Загальні питання про університет",
            "admission_rules": "Правила вступу та вимоги",
            "faculty_info": "Інформація про факультети",
            "career_paths": "Кар'єрні шляхи випускників",
            "documents_info": "Документи для вступу",
            "general_info": "Загальна інформація"
        }
        
        for name, description in collections_config.items():
            self.chroma_client.get_or_create_collection(
                name=name,
                metadata={"description": description}
            )
        
        # Перевірити чи є дані
        if self._is_empty():
            logger.info("Knowledge base is empty, ingesting documents...")
            await self.ingest_all()
        else:
            logger.info("Knowledge base already populated")
    
    def _is_empty(self) -> bool:
        """Перевірити чи є дані в collections"""
        collections = self.chroma_client.list_collections()
        for collection in collections:
            if collection.count() > 0:
                return False
        return True
    
    async def ingest_all(self):
        """Завантажити всі документи"""
        logger.info("Starting knowledge base ingestion...")
        
        markdown_files = list(self.data_dir.rglob("*.md"))
        logger.info(f"Found {len(markdown_files)} markdown files")
        
        for filepath in markdown_files:
            try:
                await self.ingest_file(filepath)
            except Exception as e:
                logger.error(f"Failed to ingest {filepath}: {e}")
        
        logger.info("Ingestion complete!")
    
    async def ingest_file(self, filepath: Path):
        """Завантажити один markdown файл"""
        logger.info(f"Ingesting: {filepath}")
        
        content = filepath.read_text(encoding="utf-8")
        
        # Визначити collection на основі шляху
        collection_name = self._get_collection_name(filepath)
        
        # Розділити на chunks
        chunks = self._split_into_chunks(content, filepath)
        
        # Згенерувати embeddings
        embeddings = self.embedding_model.encode(
            [chunk["content"] for chunk in chunks],
            show_progress_bar=False,
            batch_size=32
        )
        
        # Додати до ChromaDB
        collection = self.chroma_client.get_collection(collection_name)
        
        collection.add(
            ids=[chunk["id"] for chunk in chunks],
            embeddings=embeddings.tolist(),
            documents=[chunk["content"] for chunk in chunks],
            metadatas=[chunk["metadata"] for chunk in chunks]
        )
        
        logger.info(
            f"Added {len(chunks)} chunks to '{collection_name}'"
        )
    
    def _get_collection_name(self, filepath: Path) -> str:
        """Визначити collection на основі шляху"""
        parts = filepath.parts
        
        if "faculties" in parts:
            return "faculty_info"
        elif "admission" in parts:
            return "admission_rules"
        elif "career" in parts:
            return "career_paths"
        elif "documents" in parts:
            return "documents_info"
        elif "general" in parts:
            return "general_info"
        elif filepath.name == "faq.md":
            return "university_faq"
        else:
            return "general_info"
    
    def _split_into_chunks(
        self,
        content: str,
        filepath: Path
    ) -> List[Dict]:
        """
        Розділити markdown на chunks
        Стратегія: split by headers, then by size
        """
        chunks = []
        
        # Розділити по headers
        sections = re.split(r'\n(#{1,3})\s+(.+)\n', content)
        
        current_section = "Загальна інформація"
        current_content = []
        
        for i, part in enumerate(sections):
            if i == 0:
                # Перший блок - перед першим header
                if part.strip():
                    current_content.append(part.strip())
            elif i % 3 == 1:
                # Header marker
                level = part
            elif i % 3 == 2:
                # Header text
                current_section = part.strip()
            elif i % 3 == 0:
                # Content
                content_text = part.strip()
                if content_text:
                    # Додати section title
                    full_text = f"## {current_section}\n\n{content_text}"
                    
                    # Якщо занадто довгий, розділити далі
                    if len(full_text) > 2000:
                        sub_chunks = self._split_by_size(full_text)
                        for sub in sub_chunks:
                            chunks.append({
                                "id": str(uuid.uuid4()),
                                "content": sub,
                                "metadata": {
                                    "source": str(filepath.relative_to(self.data_dir)),
                                    "section": current_section,
                                    "category": self._get_category(filepath),
                                    "char_count": len(sub)
                                }
                            })
                    else:
                        chunks.append({
                            "id": str(uuid.uuid4()),
                            "content": full_text,
                            "metadata": {
                                "source": str(filepath.relative_to(self.data_dir)),
                                "section": current_section,
                                "category": self._get_category(filepath),
                                "char_count": len(full_text)
                            }
                        })
        
        return chunks
    
    def _split_by_size(self, text: str, max_size: int = 1500) -> List[str]:
        """Розділити текст за розміром з overlap"""
        chunks = []
        overlap = 200
        
        start = 0
        while start < len(text):
            end = start + max_size
            
            # Спробувати розділити по реченню
            if end < len(text):
                # Знайти останній пунктуаційний знак
                for punct in ['. ', '! ', '? ', '\n\n']:
                    last_punct = text[start:end].rfind(punct)
                    if last_punct > max_size * 0.5:
                        end = start + last_punct + len(punct)
                        break
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - overlap
        
        return chunks
    
    def _get_category(self, filepath: Path) -> str:
        """Визначити категорію з шляху"""
        parts = filepath.parts
        if "faculties" in parts:
            return "faculty"
        elif "admission" in parts:
            return "admission"
        elif "career" in parts:
            return "career"
        elif "documents" in parts:
            return "documents"
        else:
            return "general"
```

---

## 🔍 Retrieval Engine

```python
# knowledge/retriever.py
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer, CrossEncoder
from typing import List, Dict, Optional
import logging
import re

from config import settings

logger = logging.getLogger(__name__)


class KnowledgeRetriever:
    """
    Retrieval engine з hybrid search та reranking
    """
    
    def __init__(self):
        # ChromaDB
        self.chroma_client = chromadb.PersistentClient(
            path="./chroma_db",
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Embedding model
        self.embedding_model = SentenceTransformer(
            settings.EMBEDDING_MODEL,
            device="cuda" if settings.USE_GPU else "cpu"
        )
        
        # Reranker (опціонально)
        try:
            self.reranker = CrossEncoder(
                "BAAI/bge-reranker-large",
                device="cuda" if settings.USE_GPU else "cpu"
            )
            self.use_reranker = True
        except Exception as e:
            logger.warning(f"Reranker not available: {e}")
            self.use_reranker = False
    
    async def search(
        self,
        query: str,
        collection_name: str = None,
        top_k: int = 5,
        category_filter: Optional[str] = None,
        use_reranking: bool = True
    ) -> List[Dict]:
        """
        Пошук в knowledge base
        
        Args:
            query: Пошуковий запит
            collection_name: Назва collection (None = шукати у всіх)
            top_k: Кількість результатів
            category_filter: Фільтр по категорії
            use_reranking: Використати reranker
        
        Returns:
            Список документів з scores
        """
        # 1. Generate query embedding
        query_embedding = self.embedding_model.encode(
            query,
            show_progress_bar=False
        ).tolist()
        
        # 2. Determine collections to search
        if collection_name:
            collections = [self.chroma_client.get_collection(collection_name)]
        else:
            collections = self.chroma_client.list_collections()
        
        # 3. Vector search in each collection
        all_results = []
        for collection in collections:
            # Build filter
            where_filter = None
            if category_filter:
                where_filter = {"category": category_filter}
            
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=min(top_k * 3, 20),  # Більше для reranking
                where=where_filter
            )
            
            # Format results
            if results['ids']:
                for i in range(len(results['ids'][0])):
                    all_results.append({
                        "id": results['ids'][0][i],
                        "content": results['documents'][0][i],
                        "metadata": results['metadatas'][0][i],
                        "distance": results['distances'][0][i] if 'distances' in results else None,
                        "score": 1 - (results['distances'][0][i] if 'distances' in results else 0),
                        "collection": collection.name
                    })
        
        # 4. Sort by score
        all_results.sort(key=lambda x: x["score"], reverse=True)
        
        # 5. Rerank
        if use_reranking and self.use_reranker and all_results:
            all_results = await self._rerank(query, all_results)
        
        # 6. Return top_k
        return all_results[:top_k]
    
    async def _rerank(
        self,
        query: str,
        results: List[Dict]
    ) -> List[Dict]:
        """Rerank результатів за допомогою cross-encoder"""
        if not results:
            return results
        
        # Prepare pairs
        pairs = [[query, r["content"]] for r in results]
        
        # Get rerank scores
        rerank_scores = self.reranker.predict(pairs)
        
        # Add rerank scores
        for i, result in enumerate(results):
            result["rerank_score"] = float(rerank_scores[i])
        
        # Sort by rerank score
        results.sort(key=lambda x: x["rerank_score"], reverse=True)
        
        return results
    
    def format_context(
        self,
        results: List[Dict],
        max_length: int = 3000
    ) -> str:
        """Форматувати результати для LLM context"""
        context_parts = []
        current_length = 0
        
        for i, result in enumerate(results, 1):
            source = result["metadata"].get("source", "unknown")
            content = result["content"].strip()
            
            # Format
            formatted = f"[Джерело {i}: {source}]\n{content}\n"
            
            if current_length + len(formatted) > max_length:
                break
            
            context_parts.append(formatted)
            current_length += len(formatted)
        
        return "\n---\n\n".join(context_parts)
    
    async def search_with_bm25(
        self,
        query: str,
        collection_name: str,
        top_k: int = 10
    ) -> List[Dict]:
        """BM25 keyword search (для hybrid)"""
        collection = self.chroma_client.get_collection(collection_name)
        
        # Get all documents (for small collections)
        all_docs = collection.get()
        
        if not all_docs['documents']:
            return []
        
        # Simple BM25 implementation
        from rank_bm25 import BM25Okapi
        
        # Tokenize
        tokenized_docs = [
            self._tokenize(doc) for doc in all_docs['documents']
        ]
        bm25 = BM25Okapi(tokenized_docs)
        
        tokenized_query = self._tokenize(query)
        scores = bm25.get_scores(tokenized_query)
        
        # Get top results
        top_indices = scores.argsort()[-top_k:][::-1]
        
        results = []
        for idx in top_indices:
            if scores[idx] > 0:
                results.append({
                    "id": all_docs['ids'][idx],
                    "content": all_docs['documents'][idx],
                    "metadata": all_docs['metadatas'][idx],
                    "bm25_score": float(scores[idx])
                })
        
        return results
    
    def _tokenize(self, text: str) -> List[str]:
        """Tokenize text для BM25"""
        # Lowercase, remove punctuation, split
        text = re.sub(r'[^\w\s]', ' ', text.lower())
        return text.split()
```

---

## 🔀 Hybrid Search

```python
# knowledge/hybrid_search.py
import logging
from typing import List, Dict

from .retriever import KnowledgeRetriever

logger = logging.getLogger(__name__)


class HybridSearchEngine:
    """
    Hybrid search: Vector + BM25 з RRF fusion
    """
    
    def __init__(self, retriever: KnowledgeRetriever):
        self.retriever = retriever
    
    async def search(
        self,
        query: str,
        collections: List[str] = None,
        top_k: int = 5,
        vector_weight: float = 0.7,
        bm25_weight: float = 0.3
    ) -> List[Dict]:
        """
        Hybrid search з Reciprocal Rank Fusion
        
        Args:
            query: Пошуковий запит
            collections: Collections для пошуку
            top_k: Кількість результатів
            vector_weight: Вага vector search (0-1)
            bm25_weight: Вага BM25 search (0-1)
        """
        collections = collections or ["university_faq", "admission_rules", "faculty_info", "career_paths", "documents_info"]
        
        # Vector search
        vector_results = await self.retriever.search(
            query=query,
            collection_name=None,  # Усі
            top_k=top_k * 3,
            use_reranking=False
        )
        
        # BM25 search в кожній collection
        bm25_results = []
        for collection_name in collections:
            results = await self.retriever.search_with_bm25(
                query=query,
                collection_name=collection_name,
                top_k=10
            )
            bm25_results.extend(results)
        
        # RRF (Reciprocal Rank Fusion)
        k = 60  # RRF constant
        scores = {}
        
        # Vector scores
        for rank, result in enumerate(vector_results, 1):
            doc_id = result["id"]
            scores[doc_id] = scores.get(doc_id, 0) + vector_weight / (k + rank)
        
        # BM25 scores
        for rank, result in enumerate(bm25_results, 1):
            doc_id = result["id"]
            scores[doc_id] = scores.get(doc_id, 0) + bm25_weight / (k + rank)
        
        # Combine with scores
        all_docs = {r["id"]: r for r in vector_results + bm25_results}
        
        final_results = []
        for doc_id, score in sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_k]:
            if doc_id in all_docs:
                result = all_docs[doc_id]
                result["hybrid_score"] = score
                final_results.append(result)
        
        return final_results
```

---

## 🔌 MCP Server Interface

```python
# knowledge/mcp_server.py
"""
MCP (Model Context Protocol) server для надання агенту
доступу до knowledge base через стандартизований протокол
"""
from mcp.server import Server
from mcp.types import Tool, TextContent
import asyncio
import json
import logging

from .retriever import KnowledgeRetriever
from .hybrid_search import HybridSearchEngine

logger = logging.getLogger(__name__)


# MCP Server
app = Server("knowledge-base")

# Global instances
_retriever = None
_hybrid = None


def get_retriever():
    global _retriever
    if _retriever is None:
        _retriever = KnowledgeRetriever()
    return _retriever


def get_hybrid():
    global _hybrid
    if _hybrid is None:
        _hybrid = HybridSearchEngine(get_retriever())
    return _hybrid


@app.list_tools()
async def list_tools() -> list[Tool]:
    """Список доступних tools"""
    return [
        Tool(
            name="search_knowledge",
            description="Пошук інформації в базі знань університету. Використовуй для відповідей на питання абітурієнтів.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Пошуковий запит українською"
                    },
                    "collection": {
                        "type": "string",
                        "description": "Назва колекції: university_faq, admission_rules, faculty_info, career_paths, documents_info, general_info",
                        "enum": [
                            "university_faq",
                            "admission_rules",
                            "faculty_info",
                            "career_paths",
                            "documents_info",
                            "general_info"
                        ]
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "Кількість результатів (1-10)",
                        "default": 5,
                        "minimum": 1,
                        "maximum": 10
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="hybrid_search",
            description="Розширений пошук з комбінацією vector та keyword search",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Пошуковий запит"
                    },
                    "top_k": {
                        "type": "integer",
                        "default": 5
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="get_specialties",
            description="Отримати список спеціальностей",
            inputSchema={
                "type": "object",
                "properties": {
                    "faculty_name": {
                        "type": "string",
                        "description": "Назва факультету (опціонально)"
                    }
                }
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Виконати tool"""
    try:
        if name == "search_knowledge":
            return await _search_knowledge(arguments)
        elif name == "hybrid_search":
            return await _hybrid_search(arguments)
        elif name == "get_specialties":
            return await _get_specialties(arguments)
        else:
            raise ValueError(f"Unknown tool: {name}")
    except Exception as e:
        logger.error(f"Tool error: {e}", exc_info=True)
        return [TextContent(
            type="text",
            text=f"Error: {str(e)}"
        )]


async def _search_knowledge(arguments: dict) -> list[TextContent]:
    """Search в knowledge base"""
    query = arguments["query"]
    collection = arguments.get("collection")
    top_k = arguments.get("top_k", 5)
    
    retriever = get_retriever()
    results = await retriever.search(
        query=query,
        collection_name=collection,
        top_k=top_k
    )
    
    # Format results
    if not results:
        return [TextContent(
            type="text",
            text=f"За запитом '{query}' нічого не знайдено."
        )]
    
    context = retriever.format_context(results)
    
    return [TextContent(
        type="text",
        text=f"Знайдено {len(results)} релевантних документів:\n\n{context}"
    )]


async def _hybrid_search(arguments: dict) -> list[TextContent]:
    """Hybrid search"""
    query = arguments["query"]
    top_k = arguments.get("top_k", 5)
    
    hybrid = get_hybrid()
    results = await hybrid.search(query=query, top_k=top_k)
    
    if not results:
        return [TextContent(
            type="text",
            text=f"За запитом '{query}' нічого не знайдено."
        )]
    
    retriever = get_retriever()
    context = retriever.format_context(results)
    
    return [TextContent(
        type="text",
        text=f"Hybrid search знайшов {len(results)} результатів:\n\n{context}"
    )]


async def _get_specialties(arguments: dict) -> list[TextContent]:
    """Отримати спеціальності"""
    import asyncpg
    
    from config import settings
    
    conn = await asyncpg.connect(settings.POSTGRES_URL)
    
    try:
        faculty_name = arguments.get("faculty_name")
        
        if faculty_name:
            query = """
                SELECT s.code, s.name, s.degree_level, s.passing_score_2025
                FROM specialties s
                JOIN faculties f ON s.faculty_id = f.id
                WHERE f.name ILIKE $1 AND s.is_active = TRUE
                ORDER BY s.code
            """
            rows = await conn.fetch(query, f"%{faculty_name}%")
        else:
            query = """
                SELECT s.code, s.name, s.degree_level, s.passing_score_2025, f.name as faculty
                FROM specialties s
                JOIN faculties f ON s.faculty_id = f.id
                WHERE s.is_active = TRUE
                ORDER BY f.name, s.code
            """
            rows = await conn.fetch(query)
        
        if not rows:
            return [TextContent(
                type="text",
                text="Спеціальностей не знайдено."
            )]
        
        # Format
        result = "Спеціальності:\n\n"
        for row in rows:
            result += f"📚 {row['code']} - {row['name']}\n"
            result += f"   Рівень: {row['degree_level']}\n"
            if row.get('passing_score_2025'):
                result += f"   Прохідний бал 2025: {row['passing_score_2025']}\n"
            if row.get('faculty'):
                result += f"   Факультет: {row['faculty']}\n"
            result += "\n"
        
        return [TextContent(type="text", text=result)]
        
    finally:
        await conn.close()


async def main():
    """Запустити MCP server"""
    from mcp.server.stdio import stdio_server
    
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
```

---

## 📝 Приклад Knowledge Base Documents

### data/faculties/computer-science.md

```markdown
# Факультет Інформатики

## Загальна інформація

Факультет інформатики заснований у 1965 році і є одним з найстаріших в Україні.
На факультеті навчається близько 1500 студентів.

**Декан**: професор Петренко Іван Олександрович
**Телефон**: +380 (44) 123-45-67
**Email**: info@cs.university.ua
**Адреса**: корпус 7, ауд. 301

## Кафедри

### Кафедра комп'ютерних наук
- Завідувач: доцент Сидоренко М.В.
- Спеціалізація: штучний інтелект, машинне навчання
- Кількість викладачів: 15

### Кафедра програмної інженерії
- Завідувач: професор Коваленко О.П.
- Спеціалізація: розробка ПЗ, веб-технології
- Кількість викладачів: 12

## Спеціальності

### 121 - Інженерія програмного забезпечення
- **Рівень**: бакалавр
- **Тривалість**: 4 роки
- **Прохідний бал 2025**: 175.5
- **Конкурсні предмети**: математика, українська мова, фізика або англійська

### 122 - Комп'ютерні науки
- **Рівень**: бакалавр
- **Тривалість**: 4 роки
- **Прохідний бал 2025**: 180.0
- **Конкурсні предмети**: математика, українська мова, англійська

### 123 - Комп'ютерна інженерія
- **Рівень**: бакалавр
- **Тривалість**: 4 роки
- **Прохідний бал 2025**: 170.2

## Міжнародні зв'язки

Факультет має партнерства з:
- University of Warsaw (Польща)
- Technical University of Munich (Німеччина)
- Stanford University (США)
- MIT (США)

## Наукові напрямки

- Штучний інтелект та машинне навчання
- Кібербезпека
- Великі дані та аналітика
- Розподілені системи
- Квантові обчислення
```

### data/admission/requirements.md

```markdown
# Вимоги до вступу 2026

## Загальні вимоги

Для вступу на **бакалаврат** абітурієнт повинен:

1. Мати повну загальну середню освіту
2. Подати документи у встановлені терміни
3. Скласти НМТ (Національний мультипредметний тест)
4. Пройти конкурсний відбір

## Необхідні сертифікати НМТ

- **Українська мова** (обов'язково)
- **Математика** (обов'язково для технічних спеціальностей)
- **Історія України** (обов'язково)
- **Англійська мова** або **фізика** або **хімія** або **біологія** (на вибір)

## Вагові коефіцієнти

| Предмет | Мінімальний бал | Коефіцієнт для спеціальностей |
|---------|----------------|------------------------------|
| Українська мова | 100 | 0.3 - 0.4 |
| Математика | 100 | 0.4 - 0.5 |
| Третій предмет | 100 | 0.2 - 0.3 |

## Дедлайни 2026

- **Початок прийому документів**: 1 липня 2026
- **Закінчення прийому**: 25 липня 2026
- **Оприлюднення рейтингових списків**: 1 серпня 2026
- **Зарахування**: до 10 серпня 2026

## Пільги

- Відстрочка від призову (для військовозобов'язаних)
- Цільові місця (для вступників з окупованих територій)
- Сільський коефіцієнт (1.02 для сільської місцевості)
```

---

## 🐳 Docker Setup

```dockerfile
# knowledge-service/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# System deps
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Python deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy code
COPY . .

# Knowledge data
COPY data /app/knowledge/data

# Pre-download embedding model
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-m3')"

EXPOSE 8006

CMD ["python", "mcp_server.py"]
```

---

## 🧪 Тестування

```python
# knowledge/tests/test_retriever.py
import pytest
from retriever import KnowledgeRetriever


@pytest.mark.asyncio
async def test_search_faculty_info():
    retriever = KnowledgeRetriever()
    
    results = await retriever.search(
        query="Які спеціальності на факультеті інформатики?",
        collection_name="faculty_info",
        top_k=3
    )
    
    assert len(results) > 0
    assert all("content" in r for r in results)
    assert any("121" in r["content"] or "комп'ютерн" in r["content"].lower() 
               for r in results)


@pytest.mark.asyncio
async def test_search_admission():
    retriever = KnowledgeRetriever()
    
    results = await retriever.search(
        query="Які документи потрібні для вступу?",
        collection_name="admission_rules",
        top_k=3
    )
    
    assert len(results) > 0


@pytest.mark.asyncio
async def test_hybrid_search():
    from hybrid_search import HybridSearchEngine
    
    retriever = KnowledgeRetriever()
    hybrid = HybridSearchEngine(retriever)
    
    results = await hybrid.search(
        query="прохідний бал комп'ютерні науки"
    )
    
    assert len(results) > 0
    assert all("hybrid_score" in r for r in results)
```

---

## 📊 Метрики

```python
from prometheus_client import Counter, Histogram

kb_searches = Counter(
    'kb_searches_total',
    'Total knowledge base searches',
    ['collection', 'method']
)

kb_search_duration = Histogram(
    'kb_search_duration_seconds',
    'Knowledge base search duration'
)

kb_results_count = Histogram(
    'kb_results_count',
    'Number of results returned'
)
```

---

## 📋 TODO

- [ ] Implement query expansion
- [ ] Add HyDE (Hypothetical Document Embeddings)
- [ ] Multi-modal search (images, PDFs)
- [ ] Auto-update knowledge base
- [ ] Admin UI для управління документами
- [ ] A/B testing different retrieval strategies
- [ ] Cache popular queries
- [ ] Analytics on knowledge gaps

---

**Версія**: 1.0  
**Статус**: ✅ Готово до реалізації
