"""P5-2 (F5): fake embeddings, the in-memory store, and the VECTOR_STORE selector."""

import math
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from rag.embeddings import FakeEmbeddings
from rag.vector_store import (
    Document,
    InMemoryVectorStore,
    PgVectorStore,
    get_vector_store,
    reset_vector_store,
)
from tests.pg import new_database

ROOT = Path(__file__).resolve().parents[2]


def _doc(
    emb: FakeEmbeddings, id_: str, text: str, category: str = "login_issue", tenant: str = "t1"
) -> Document:
    return Document(
        id=id_,
        text=text,
        metadata={
            "article_id": id_.split("#")[0],
            "title": "T",
            "category": category,
            "source": f"kb://{id_}",
            "heading": "H",
            "tenant": tenant,
        },
        vector=emb.embed_query(text),
    )


T1 = {"tenant": "t1"}


def _dot(u: list[float], v: list[float]) -> float:
    return sum(x * y for x, y in zip(u, v, strict=True))


def test_embeddings_are_deterministic_384_dim_and_normalised():
    emb = FakeEmbeddings()
    a, b = emb.embed_query("reset my MFA device"), emb.embed_query("reset my MFA device")
    assert a == b
    assert len(a) == 384
    assert math.isclose(math.sqrt(sum(x * x for x in a)), 1.0, rel_tol=1e-9)
    assert emb.embed_documents(["x y", "z"]) == [emb.embed_query("x y"), emb.embed_query("z")]


def test_embeddings_honour_dimensions_and_empty_text():
    assert len(FakeEmbeddings(dimensions=64).embed_query("hello")) == 64
    assert FakeEmbeddings().embed_query("") == [0.0] * 384


def test_similar_text_scores_higher_than_unrelated():
    emb = FakeEmbeddings()
    q = emb.embed_query("locked out after MFA attempts")
    near = emb.embed_query("recover account locked by MFA attempts")
    far = emb.embed_query("invoice refund seats billing cycle")
    assert _dot(q, near) > _dot(q, far)


async def test_in_memory_add_search_delete_count():
    emb, store = FakeEmbeddings(), InMemoryVectorStore()
    await store.add_documents(
        [
            _doc(emb, "mfa#0", "MFA lockout recovery steps", "login_issue"),
            _doc(emb, "bill#0", "refund for unused seats billing", "billing"),
        ]
    )
    assert await store.count() == 2
    hits = await store.search(emb.embed_query("locked out MFA"), top_k=2, filters=T1)
    assert hits[0].document.id == "mfa#0"
    assert hits[0].score >= hits[1].score
    billing = await store.search(
        emb.embed_query("locked out MFA"), filters={**T1, "category": "billing"}
    )
    assert [h.document.id for h in billing] == ["bill#0"]
    await store.delete(["mfa#0"], "t1")
    assert await store.count() == 1
    await store.add_documents([_doc(emb, "bill#0", "refund for unused seats billing", "billing")])
    assert await store.count() == 1  # same id replaces
    assert await store.health() is True


def test_selector_returns_memory_store_and_caches():
    mem = get_vector_store(SimpleNamespace(vector_store="memory"), fresh=True)
    assert isinstance(mem, InMemoryVectorStore)
    assert get_vector_store(SimpleNamespace(vector_store="memory")) is mem
    reset_vector_store()


def test_selector_picks_pgvector_without_connecting():
    settings = SimpleNamespace(
        vector_store="pgvector",
        database_url="postgresql+asyncpg://u:p@nowhere:5432/db",
        embedding_dimensions=3,
    )

    assert isinstance(get_vector_store(settings, fresh=True), PgVectorStore)
    reset_vector_store()


def test_the_driver_is_not_imported_at_module_level():
    source = (ROOT / "rag" / "vector_store.py").read_text(encoding="utf-8")
    top_level = [ln for ln in source.splitlines() if ln.startswith(("import ", "from "))]
    assert not any("psycopg" in ln for ln in top_level)


def test_nothing_outside_rag_imports_concrete_stores():
    pattern = re.compile(r"InMemoryVectorStore|PgVectorStore|rag\.vector_store")
    offenders = []
    for folder in ("backend", "agents", "memory", "integrations"):
        base = ROOT / folder
        if not base.exists():
            continue
        for path in base.rglob("*.py"):
            if pattern.search(path.read_text(encoding="utf-8")):
                offenders.append(str(path))
    assert offenders == []


async def test_a_search_without_a_tenant_is_refused():
    emb, store = FakeEmbeddings(), InMemoryVectorStore()
    await store.add_documents([_doc(emb, "mfa#0", "MFA lockout recovery steps")])
    with pytest.raises(ValueError):
        await store.search(emb.embed_query("MFA"))
    with pytest.raises(ValueError):
        await store.search(emb.embed_query("MFA"), filters={"category": "login_issue"})


async def test_two_tenants_with_the_same_chunk_id_never_see_or_overwrite_each_other():
    emb, store = FakeEmbeddings(), InMemoryVectorStore()
    await store.add_documents(
        [
            _doc(emb, "mfa#0", "tenant one MFA lockout", tenant="t1"),
            _doc(emb, "mfa#0", "tenant two MFA lockout", tenant="t2"),
        ]
    )
    assert await store.count() == 2
    one = await store.search(emb.embed_query("MFA lockout"), filters={"tenant": "t1"})
    two = await store.search(emb.embed_query("MFA lockout"), filters={"tenant": "t2"})
    assert [h.document.text for h in one] == ["tenant one MFA lockout"]
    assert [h.document.text for h in two] == ["tenant two MFA lockout"]
    await store.delete(["mfa#0"], "t1")
    assert [
        h.document.text
        for h in await store.search(emb.embed_query("MFA"), filters={"tenant": "t2"})
    ] == ["tenant two MFA lockout"]


def _row(id_: str, vector: list[float], tenant: str = "a", **meta) -> Document:
    return Document(id_, f"text {id_}", vector, {"tenant": tenant, **meta})


async def test_pgvector_ranks_filters_and_keeps_tenants_apart():
    store = PgVectorStore(new_database(), 3)
    assert await store.count() == 0
    assert await store.search([1, 0, 0], filters={"tenant": "a"}) == []

    await store.add_documents(
        [
            _row("near", [1, 0, 0], category="billing"),
            _row("far", [0, 1, 0], category="other"),
            _row("near", [1, 0, 0], tenant="b"),
        ]
    )

    hits = await store.search([1, 0, 0], filters={"tenant": "a"})
    assert [h.document.id for h in hits] == ["near", "far"]
    assert hits[0].score == pytest.approx(1.0)
    only = await store.search([1, 0, 0], filters={"tenant": "a", "category": "other"})
    assert [h.document.id for h in only] == ["far"]
    with pytest.raises(ValueError):
        await store.search([1, 0, 0])

    await store.delete(["near"], tenant="a")
    assert await store.count() == 2
    assert await store.search([1, 0, 0], filters={"tenant": "b"})
    await store.clear()
    assert await store.count() == 0


async def test_pgvector_refuses_a_table_with_another_vector_size():
    url = new_database()
    await PgVectorStore(url, 3).add_documents([_row("one", [1, 0, 0])])

    with pytest.raises(ValueError, match="3-dimension"):
        await PgVectorStore(url, 4).add_documents([_row("two", [1, 0, 0, 0])])
