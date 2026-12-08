"""Knowledge document ingestion over the real API: upload, extract, chunk, embed, index, search,
delete, reprocess, failure and tenant isolation. Offline: fake embeddings, in-memory store."""

import io
import uuid

import psycopg
import pytest

from app.core.security import create_access_token
from rag.ingest import get_vector_store
from tests.pg import sync_url

P = "/api/v1/knowledge"
OTHER_TENANT = "00000000-0000-4000-8000-0000000000aa"

BODY = (
    "# Quasar widget calibration\n\n"
    "To calibrate a quasar widget, rotate the flux dial twice and press the reset lever.\n\n"
    "## Troubleshooting\n\nIf the quasar widget hums, replace the flux capacitor seal.\n"
)


@pytest.fixture
def env(fresh_db, tmp_path, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setenv("DOCUMENT_STORAGE_PATH", str(tmp_path / "docs"))
    get_settings.cache_clear()
    from rag.vector_store import reset_vector_store

    reset_vector_store()
    yield tmp_path
    reset_vector_store()


@pytest.fixture
def client(env, client):
    """The app starts only after the private database and storage are set."""
    return client


def _upload(client, headers, name, data, category=None):
    form = {"category": category} if category else None
    return client.post(f"{P}/documents", headers=headers, files={"file": (name, data)}, data=form)


def _unique(text: str) -> bytes:
    return (text + f"\n\nReference {uuid.uuid4().hex}\n").encode()


def _pdf(text: str) -> bytes:
    """A tiny valid one-page PDF whose text layer is `text`."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = b"%PDF-1.4\n", []
    for i, obj in enumerate(objs, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return out


def _docx(heading: str, text: str) -> bytes:
    from docx import Document

    doc = Document()
    doc.add_heading(heading, level=1)
    doc.add_paragraph(text)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _search(client, headers, query):
    r = client.post(f"{P}/search", headers=headers, json={"query": query, "top_k": 5})
    assert r.status_code == 200, r.text
    return r.json()["results"]


def _indexed(client, headers, name, data, **kw):
    r = _upload(client, headers, name, data, **kw)
    assert r.status_code == 202, r.text
    doc = client.get(f"{P}/documents/{r.json()['document']['id']}", headers=headers).json()
    assert doc["status"] == "indexed", doc
    return doc


def test_a_markdown_upload_is_extracted_chunked_indexed_and_searchable(client, agent_headers, env):
    doc = _indexed(client, agent_headers, "quasar.md", _unique(BODY))
    assert doc["chunk_count"] >= 2 and doc["error"] == ""
    assert doc["latest_job"]["status"] == "succeeded" and doc["latest_job"]["stage"] == "done"
    chunks = client.get(f"{P}/documents/{doc['id']}/chunks", headers=agent_headers).json()
    assert [c["ordinal"] for c in chunks] == list(range(len(chunks)))
    assert {c["heading"] for c in chunks} >= {"Quasar widget calibration", "Troubleshooting"}
    stored = list((env / "docs").rglob("v1.md"))
    assert len(stored) == 1 and stored[0].read_bytes().startswith(b"# Quasar")
    hits = _search(client, agent_headers, "calibrate quasar widget flux dial")
    assert hits and hits[0]["article_id"] == doc["id"]
    assert hits[0]["url"] == f"/knowledge/documents/{doc['id']}"
    assert hits[0]["source"].startswith(f"kb://{doc['id']}#")


@pytest.mark.parametrize(
    ("name", "make"),
    [
        (
            "notes.txt",
            lambda: _unique("Plasma conduit flushing. Flush the plasma conduit monthly."),
        ),
        ("guide.pdf", lambda: _pdf("Plasma conduit flushing. Flush the plasma conduit monthly.")),
        (
            "guide.docx",
            lambda: _docx("Plasma conduit flushing", "Flush the plasma conduit monthly."),
        ),
    ],
)
def test_every_supported_format_is_extracted_and_found(client, agent_headers, env, name, make):
    doc = _indexed(client, agent_headers, name, make())
    hits = _search(client, agent_headers, "flush plasma conduit monthly")
    assert doc["file_type"] == name.split(".")[1]
    assert any(h["article_id"] == doc["id"] for h in hits)


@pytest.mark.parametrize(
    ("name", "data", "message"),
    [
        ("virus.exe", b"MZ....", "Unsupported"),
        ("fake.pdf", b"just text, not a pdf", "not a PDF"),
        ("fake.docx", b"just text, not a zip", "not a DOCX"),
        ("bin.txt", b"abc\x00def", "not plain text"),
        ("empty.md", b"", "empty"),
    ],
)
def test_invalid_files_are_refused_with_a_clear_reason(
    client, agent_headers, env, name, data, message
):
    r = _upload(client, agent_headers, name, data)
    assert r.status_code == 400 and message in r.json()["detail"]
    assert client.get(f"{P}/documents", headers=agent_headers).json()["total"] == 0


def test_an_oversized_file_is_refused_and_an_unknown_category_too(
    client, agent_headers, env, monkeypatch
):
    from app.core.config import get_settings

    monkeypatch.setenv("MAX_UPLOAD_MB", "1")
    get_settings.cache_clear()
    big = _upload(client, agent_headers, "big.txt", b"a" * (1024 * 1024 + 5))
    assert big.status_code == 413 and "larger than 1 MB" in big.json()["detail"]
    bad = _upload(client, agent_headers, "x.md", _unique(BODY), category="nonsense")
    assert bad.status_code == 400


def test_the_same_file_twice_is_a_duplicate_and_a_changed_file_is_version_two(
    client, agent_headers, env
):
    first = _upload(client, agent_headers, "same.md", BODY.encode())
    assert first.status_code == 202
    again = _upload(client, agent_headers, "same.md", BODY.encode())
    assert again.status_code == 409
    assert again.headers["X-Existing-Document"] == first.json()["document"]["id"]
    changed = _upload(client, agent_headers, "same.md", (BODY + "\nMore text.\n").encode())
    assert changed.status_code == 202 and changed.json()["document"]["version"] == 2


def test_roles_viewer_cannot_upload_agent_cannot_delete(
    client, agent_headers, viewer_headers, admin_headers, env
):
    assert _upload(client, viewer_headers, "v.md", _unique(BODY)).status_code == 403
    doc = _indexed(client, agent_headers, "r.md", _unique(BODY))
    assert client.get(f"{P}/documents", headers=viewer_headers).status_code == 200
    assert client.delete(f"{P}/documents/{doc['id']}", headers=agent_headers).status_code == 403
    assert client.delete(f"{P}/documents/{doc['id']}", headers=admin_headers).status_code == 204


def test_delete_removes_vectors_chunks_file_and_search_results(
    client, agent_headers, admin_headers, env
):
    import asyncio

    doc = _indexed(client, agent_headers, "gone.md", _unique(BODY))
    store = get_vector_store(__import__("app.core.config", fromlist=["x"]).get_settings())
    before = asyncio.run(store.count())
    assert before >= doc["chunk_count"] and _search(
        client, agent_headers, "quasar widget flux dial"
    )
    assert client.delete(f"{P}/documents/{doc['id']}", headers=admin_headers).status_code == 204
    assert asyncio.run(store.count()) == before - doc["chunk_count"]
    assert _search(client, agent_headers, "quasar widget flux dial") == []
    assert client.get(f"{P}/documents/{doc['id']}", headers=agent_headers).status_code == 404
    assert list((env / "docs").rglob("*.md")) == []


def test_reprocessing_rebuilds_from_the_stored_file_and_leaves_no_stale_chunks(
    client, agent_headers, env
):
    import asyncio

    from app.core.config import get_settings

    doc = _indexed(client, agent_headers, "again.md", _unique(BODY))
    store = get_vector_store(get_settings())
    count = asyncio.run(store.count())
    r = client.post(f"{P}/documents/{doc['id']}/reprocess", headers=agent_headers)
    assert r.status_code == 202
    after = client.get(f"{P}/documents/{doc['id']}", headers=agent_headers).json()
    assert after["status"] == "indexed" and after["chunk_count"] == doc["chunk_count"]
    assert asyncio.run(store.count()) == count
    jobs = client.get(f"{P}/jobs?document_id={doc['id']}", headers=agent_headers).json()
    assert jobs["total"] == 2 and {j["status"] for j in jobs["items"]} == {"succeeded"}


def test_a_pdf_with_no_text_fails_visibly_and_a_provider_error_can_be_retried(
    client, agent_headers, env, monkeypatch
):
    empty = _upload(client, agent_headers, "scan.pdf", _pdf(""))
    detail = client.get(
        f"{P}/documents/{empty.json()['document']['id']}", headers=agent_headers
    ).json()
    assert detail["status"] == "failed" and "no extractable text" in detail["error"]
    assert (
        detail["latest_job"]["status"] == "failed" and detail["latest_job"]["stage"] == "extracting"
    )

    from app.services import ingestion_service
    from rag.embeddings import EmbeddingError

    real_build = ingestion_service.build_embeddings

    def broken(_settings):
        raise EmbeddingError("provider down")

    monkeypatch.setattr(ingestion_service, "build_embeddings", broken)
    failed = _upload(client, agent_headers, "later.md", _unique(BODY))
    doc = client.get(
        f"{P}/documents/{failed.json()['document']['id']}", headers=agent_headers
    ).json()
    assert doc["status"] == "failed" and doc["latest_job"]["stage"] == "embedding"
    assert "provider down" not in doc["error"] and "retry" in doc["error"].lower()
    assert _search(client, agent_headers, "quasar widget flux dial") == []

    monkeypatch.setattr(ingestion_service, "build_embeddings", real_build)
    job_id = doc["latest_job"]["id"]
    assert client.post(f"{P}/jobs/{job_id}/retry", headers=agent_headers).status_code == 202
    fixed = client.get(f"{P}/documents/{doc['id']}", headers=agent_headers).json()
    assert fixed["status"] == "indexed" and fixed["latest_job"]["attempts"] == 1
    assert (
        client.post(
            f"{P}/jobs/{fixed['latest_job']['id']}/retry", headers=agent_headers
        ).status_code
        == 409
    )


def _tenant_headers(db_url: str, tenant: str, role="agent"):
    with psycopg.connect(sync_url(db_url), autocommit=True) as con:
        con.execute(
            "INSERT INTO tenants (id, name) VALUES (%s, %s) ON CONFLICT DO NOTHING",
            (tenant, "Other"),
        )
    token = create_access_token(role, role, email=f"{role}@other.io", tenant=tenant)
    return {"Authorization": f"Bearer {token}"}


def test_another_tenant_cannot_list_read_search_change_or_delete_a_document(
    client, agent_headers, fresh_db, env
):
    doc = _indexed(client, agent_headers, "secret.md", _unique(BODY))
    other = _tenant_headers(fresh_db, OTHER_TENANT)
    admin_other = _tenant_headers(fresh_db, OTHER_TENANT, "admin")
    assert client.get(f"{P}/documents", headers=other).json()["total"] == 0
    assert client.get(f"{P}/documents/{doc['id']}", headers=other).status_code == 404
    assert client.get(f"{P}/documents/{doc['id']}/chunks", headers=other).status_code == 404
    assert client.post(f"{P}/documents/{doc['id']}/reprocess", headers=other).status_code == 404
    assert client.delete(f"{P}/documents/{doc['id']}", headers=admin_other).status_code == 404
    assert client.get(f"{P}/jobs", headers=other).json()["total"] == 0
    assert _search(client, other, "quasar widget flux dial") == []
    # the owner still has everything
    assert client.get(f"{P}/documents/{doc['id']}", headers=agent_headers).status_code == 200
    assert _search(client, agent_headers, "quasar widget flux dial")


def test_two_tenants_can_upload_the_same_file_and_each_sees_only_its_own(
    client, agent_headers, fresh_db, env
):
    data = _unique(BODY)
    mine = _indexed(client, agent_headers, "shared.md", data)
    other = _tenant_headers(fresh_db, OTHER_TENANT)
    theirs = _upload(client, other, "shared.md", data)
    assert theirs.status_code == 202  # the duplicate check is per tenant
    assert theirs.json()["document"]["id"] != mine["id"]
    ids = {h["article_id"] for h in _search(client, other, "quasar widget flux dial")}
    assert ids == {theirs.json()["document"]["id"]}
    assert {h["article_id"] for h in _search(client, agent_headers, "quasar widget flux dial")} == {
        mine["id"]
    }


def test_overview_and_config_report_real_numbers(client, agent_headers, env):
    _indexed(client, agent_headers, "o.md", _unique(BODY))
    _upload(client, agent_headers, "scan.pdf", _pdf(""))
    o = client.get(f"{P}/overview", headers=agent_headers).json()
    assert (
        o["documents"]["total"] == 2
        and o["documents"]["indexed"] == 1
        and o["documents"]["failed"] == 1
    )
    assert o["built_in_articles"] == 15 and o["chunks_indexed"] >= 2
    assert o["retrieval"]["vector_store_ok"] is True and len(o["recent_jobs"]) == 2
    c = client.get(f"{P}/config", headers=agent_headers).json()
    assert c["supported_formats"] == ["pdf", "docx", "txt", "md"] and c["chunk_window"] == 900
    assert "api_key" not in str(c).lower()


def test_unauthenticated_requests_are_refused(client, env):
    assert client.get(f"{P}/documents").status_code == 401
    assert client.post(f"{P}/documents", files={"file": ("a.md", b"x")}).status_code == 401


async def test_a_job_left_running_after_a_crash_is_marked_failed(env, client):
    from datetime import UTC, datetime, timedelta

    from app.core.database import get_sessionmaker
    from app.repositories.documents import IngestionJobRepository, KnowledgeDocumentRepository
    from app.services import ingestion_service

    async with get_sessionmaker()() as session:
        doc = await KnowledgeDocumentRepository(session).add(
            title="t", filename="c.txt", file_type="txt", size_bytes=1, content_hash="crash",
            storage_key="k", status="embedding", version=1, uploaded_by="x",
        )  # fmt: skip
        job = await IngestionJobRepository(session).add(
            document_id=doc.id, status="running", started_at=datetime.now(UTC) - timedelta(hours=2)
        )
        doc_id, job_id = doc.id, job.id
        await session.commit()
        assert await ingestion_service.recover_stale_jobs(session) == 1
    async with get_sessionmaker()() as session:
        assert (await IngestionJobRepository(session).get(job_id)).status == "failed"
        assert (await KnowledgeDocumentRepository(session).get(doc_id)).status == "failed"
