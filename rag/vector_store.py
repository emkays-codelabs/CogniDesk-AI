"""Store document vectors and search them, behind one protocol.

Does: define `Document`, `SearchHit`, the `VectorStoreService` protocol (add_documents, search,
delete, count, clear, health), `InMemoryVectorStore` (cosine similarity), `PgVectorStore`
(PostgreSQL with pgvector) and `get_vector_store(settings)`, which picks
one from `settings.vector_store`. Callers elsewhere only ever see the protocol.
Must NOT: embed text, know about tickets, customers or workflows, import `app.repositories` /
`app.models`, or import `psycopg` at module level.
"""

import asyncio
import json
import math
from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class Document:
    id: str
    text: str
    vector: list[float]
    # article_id, title, category, source, heading
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class SearchHit:
    document: Document
    score: float


class VectorStoreService(Protocol):
    async def add_documents(self, documents: list[Document]) -> None: ...

    async def search(
        self, vector: list[float], top_k: int = 5, filters: dict[str, Any] | None = None
    ) -> list[SearchHit]: ...

    async def delete(self, ids: list[str], tenant: str = "") -> None: ...

    async def count(self) -> int: ...

    async def clear(self) -> None: ...

    async def health(self) -> bool: ...


def require_tenant(filters: dict[str, Any] | None) -> dict[str, Any]:
    """A search must name its tenant; an unscoped search is refused, never answered."""
    if not filters or not filters.get("tenant"):
        raise ValueError("vector search needs a tenant filter")
    return filters


def _matches(doc: Document, filters: dict[str, Any] | None) -> bool:
    return all(doc.metadata.get(k) == v for k, v in (filters or {}).items())


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


class InMemoryVectorStore:
    def __init__(self) -> None:
        self._docs: dict[tuple[str, str], Document] = {}

    async def add_documents(self, documents: list[Document]) -> None:
        for doc in documents:
            self._docs[(doc.metadata.get("tenant", ""), doc.id)] = doc

    async def search(
        self, vector: list[float], top_k: int = 5, filters: dict[str, Any] | None = None
    ) -> list[SearchHit]:
        filters = require_tenant(filters)
        hits = [
            SearchHit(d, _cosine(vector, d.vector))
            for d in self._docs.values()
            if _matches(d, filters)
        ]
        return sorted(hits, key=lambda h: (-h.score, h.document.id))[:top_k]

    async def delete(self, ids: list[str], tenant: str = "") -> None:
        for id_ in ids:
            self._docs.pop((tenant, id_), None)

    async def count(self) -> int:
        return len(self._docs)

    async def clear(self) -> None:
        self._docs.clear()

    async def health(self) -> bool:
        return True


TABLE = "knowledge_vectors"


def _literal(vector: list[float]) -> str:
    return "[" + ",".join(repr(float(x)) for x in vector) + "]"


class PgVectorStore:
    """Vectors in PostgreSQL with the pgvector extension, one row per tenant and chunk.

    Search is exact cosine distance: no approximate index, so a tenant filter can never lose
    results. The synchronous driver runs in threads, so it works on every event loop.
    """

    def __init__(self, database_url: str, dimensions: int) -> None:
        self._dsn = database_url.replace("postgresql+asyncpg://", "postgresql://", 1)
        self._dimensions = int(dimensions)

    def _connect(self) -> Any:
        import psycopg  # lazy: the in-memory store never needs it

        return psycopg.connect(self._dsn)

    def _size(self, conn: Any) -> int | None:
        row = conn.execute(
            "SELECT atttypmod FROM pg_attribute "
            "WHERE attrelid = to_regclass(%s) AND attname = 'embedding'",
            (TABLE,),
        ).fetchone()
        return row[0] if row else None

    def _ensure_table(self, conn: Any) -> None:
        size = self._size(conn)
        if size is None:
            conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
            conn.execute(
                f"CREATE TABLE IF NOT EXISTS {TABLE} (tenant text NOT NULL, id text NOT NULL, "
                f"content text NOT NULL, metadata jsonb NOT NULL, "
                f"embedding vector({self._dimensions}) NOT NULL, PRIMARY KEY (tenant, id))"
            )
        elif size != self._dimensions:
            raise ValueError(
                f"Table {TABLE!r} holds {size}-dimension vectors but the embeddings produce "
                f"{self._dimensions}. Reindex the knowledge base to rebuild it."
            )

    def _add(self, documents: list[Document]) -> None:
        with self._connect() as conn:
            self._ensure_table(conn)
            with conn.cursor() as cur:
                cur.executemany(
                    f"INSERT INTO {TABLE} (tenant, id, content, metadata, embedding) "
                    "VALUES (%s, %s, %s, %s::jsonb, %s::vector) "
                    "ON CONFLICT (tenant, id) DO UPDATE SET content = EXCLUDED.content, "
                    "metadata = EXCLUDED.metadata, embedding = EXCLUDED.embedding",
                    [
                        (
                            d.metadata.get("tenant", ""),
                            d.id,
                            d.text,
                            json.dumps(d.metadata),
                            _literal(d.vector),
                        )
                        for d in documents
                    ],
                )

    def _search(self, vector: list[float], top_k: int, filters: dict[str, Any]) -> list[SearchHit]:
        with self._connect() as conn:
            if self._size(conn) is None:
                return []
            query = _literal(vector)
            rows = conn.execute(
                f"SELECT id, content, metadata, 1 - (embedding <=> %s::vector) FROM {TABLE} "
                "WHERE tenant = %s AND metadata @> %s::jsonb "
                "ORDER BY embedding <=> %s::vector, id LIMIT %s",
                (query, filters["tenant"], json.dumps(filters), query, top_k),
            ).fetchall()
        return [SearchHit(Document(r[0], r[1], [], r[2]), float(r[3])) for r in rows]

    def _delete(self, ids: list[str], tenant: str) -> None:
        with self._connect() as conn:
            if self._size(conn) is not None:
                conn.execute(
                    f"DELETE FROM {TABLE} WHERE tenant = %s AND id = ANY(%s)", (tenant, ids)
                )

    def _count(self) -> int:
        with self._connect() as conn:
            if self._size(conn) is None:
                return 0
            return int(conn.execute(f"SELECT count(*) FROM {TABLE}").fetchone()[0])

    def _clear(self) -> None:
        with self._connect() as conn:
            conn.execute(f"DROP TABLE IF EXISTS {TABLE}")  # recreated on the next write

    async def add_documents(self, documents: list[Document]) -> None:
        await asyncio.to_thread(self._add, documents)

    async def search(
        self, vector: list[float], top_k: int = 5, filters: dict[str, Any] | None = None
    ) -> list[SearchHit]:
        return await asyncio.to_thread(self._search, vector, top_k, require_tenant(filters))

    async def delete(self, ids: list[str], tenant: str = "") -> None:
        await asyncio.to_thread(self._delete, ids, tenant)

    async def count(self) -> int:
        return await asyncio.to_thread(self._count)

    async def clear(self) -> None:
        await asyncio.to_thread(self._clear)

    async def health(self) -> bool:
        try:
            await asyncio.to_thread(self._count)
            return True
        except Exception:
            return False


_cache: VectorStoreService | None = None


def get_vector_store(settings: Any, *, fresh: bool = False) -> VectorStoreService:
    """Pick the store named by `settings.vector_store`; cached so callers share one index."""
    global _cache
    if _cache is None or fresh:
        if settings.vector_store == "pgvector":
            _cache = PgVectorStore(settings.database_url, settings.embedding_dimensions)
        else:
            _cache = InMemoryVectorStore()
    return _cache


def reset_vector_store() -> None:
    """Drop the cached store (tests, reindex)."""
    global _cache
    _cache = None
