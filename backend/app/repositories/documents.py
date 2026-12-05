"""Knowledge documents, their chunks and their ingestion jobs. Every query is tenant-scoped."""

from datetime import datetime
from typing import Any

import sqlalchemy as sa

from app.models.entities import DocumentChunk, IngestionJob, KnowledgeDocument
from app.repositories.base import ScopedRepository, contains_any


class KnowledgeDocumentRepository(ScopedRepository[KnowledgeDocument]):
    model = KnowledgeDocument

    async def add(self, **fields: Any) -> KnowledgeDocument:
        return await self._add(KnowledgeDocument(**fields))

    async def get(self, id: str) -> KnowledgeDocument | None:
        return await self._get(id)

    async def by_hash(self, content_hash: str) -> KnowledgeDocument | None:
        stmt = self._select(KnowledgeDocument.content_hash == content_hash)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def latest_by_filename(self, filename: str) -> KnowledgeDocument | None:
        stmt = (
            self._select(KnowledgeDocument.filename == filename)
            .order_by(KnowledgeDocument.version.desc())
            .limit(1)
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def list_page(
        self, *, status: str | None, search: str | None, page: int, page_size: int
    ) -> tuple[list[KnowledgeDocument], int]:
        stmt = self._select().order_by(KnowledgeDocument.created_at.desc())
        if status:
            stmt = stmt.where(KnowledgeDocument.status == status)
        if search:
            stmt = stmt.where(
                contains_any(search, KnowledgeDocument.title, KnowledgeDocument.filename)
            )
        return await self._page(stmt, page, page_size)

    async def counts(self) -> dict[str, int]:
        stmt = (
            sa.select(KnowledgeDocument.status, sa.func.count())
            .where(KnowledgeDocument.tenant_id == self.tenant_id)
            .group_by(KnowledgeDocument.status)
        )
        return {s: n for s, n in (await self.session.execute(stmt)).all()}

    async def update(self, id: str, **values: Any) -> KnowledgeDocument | None:
        return await self._update_where(id, **values)

    async def delete(self, id: str) -> int:
        return await self._delete_where(KnowledgeDocument.id == id)


class DocumentChunkRepository(ScopedRepository[DocumentChunk]):
    model = DocumentChunk

    async def replace(self, document_id: str, rows: list[dict[str, Any]]) -> None:
        await self._delete_where(DocumentChunk.document_id == document_id)
        for row in rows:
            await self._add(DocumentChunk(document_id=document_id, **row))

    async def for_document(self, document_id: str) -> list[DocumentChunk]:
        stmt = self._select(DocumentChunk.document_id == document_id).order_by(
            DocumentChunk.ordinal
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def of_indexed_documents(self) -> list[tuple[DocumentChunk, KnowledgeDocument]]:
        """Every chunk of this tenant's indexed documents, for the keyword side of retrieval."""
        stmt = (
            sa.select(DocumentChunk, KnowledgeDocument)
            .join(KnowledgeDocument, KnowledgeDocument.id == DocumentChunk.document_id)
            .where(
                DocumentChunk.tenant_id == self.tenant_id,
                KnowledgeDocument.tenant_id == self.tenant_id,
                KnowledgeDocument.status == "indexed",
            )
            .order_by(KnowledgeDocument.created_at, DocumentChunk.ordinal)
        )
        return [(c, d) for c, d in (await self.session.execute(stmt)).all()]

    async def delete_for_document(self, document_id: str) -> int:
        return await self._delete_where(DocumentChunk.document_id == document_id)


class IngestionJobRepository(ScopedRepository[IngestionJob]):
    model = IngestionJob

    async def add(self, **fields: Any) -> IngestionJob:
        return await self._add(IngestionJob(**fields))

    async def get(self, id: str) -> IngestionJob | None:
        return await self._get(id)

    async def list_page(
        self, *, status: str | None, document_id: str | None, page: int, page_size: int
    ) -> tuple[list[IngestionJob], int]:
        stmt = self._select().order_by(IngestionJob.created_at.desc())
        if status:
            stmt = stmt.where(IngestionJob.status == status)
        if document_id:
            stmt = stmt.where(IngestionJob.document_id == document_id)
        return await self._page(stmt, page, page_size)

    async def latest_for(self, document_id: str) -> IngestionJob | None:
        stmt = (
            self._select(IngestionJob.document_id == document_id)
            .order_by(IngestionJob.created_at.desc())
            .limit(1)
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def stale_running(self, before: datetime) -> list[IngestionJob]:
        stmt = self._select(IngestionJob.status == "running", IngestionJob.started_at < before)
        return list((await self.session.execute(stmt)).scalars().all())

    async def update(self, id: str, **values: Any) -> IngestionJob | None:
        return await self._update_where(id, **values)

    async def delete_for_document(self, document_id: str) -> int:
        return await self._delete_where(IngestionJob.document_id == document_id)
