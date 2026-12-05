"""Original-file storage and text extraction: path safety, production embeddings, cleaning."""

import pytest

from app.services.document_storage import LocalDocumentStorage, storage_key
from rag.extract import ExtractionError, detect_type, extract_text, normalise


async def test_storage_round_trips_and_cleans_up_its_folders(tmp_path):
    store = LocalDocumentStorage(tmp_path)
    key = storage_key("t1", "d1", 1, "md")
    await store.put(key, b"hello")
    assert await store.get(key) == b"hello"
    await store.delete(key)
    assert list(tmp_path.rglob("*")) == []


@pytest.mark.parametrize("key", ["../outside.txt", "t1/../../outside.txt", "/etc/passwd"])
async def test_a_storage_key_cannot_leave_the_root(tmp_path, key):
    store = LocalDocumentStorage(tmp_path / "root")
    with pytest.raises(ValueError):
        await store.put(key, b"x")
    with pytest.raises(ValueError):
        await store.get(key)


def test_the_type_is_decided_by_extension_and_content_together():
    assert detect_type("A.MD", b"# x") == "md" and detect_type("n.markdown", b"x") == "md"
    for name, head in [
        ("a.exe", b"MZ"),
        ("a.pdf", b"text"),
        ("a.docx", b"text"),
        ("a.txt", b"%PDF-1"),
    ]:
        with pytest.raises(ExtractionError):
            detect_type(name, head)


def test_normalise_removes_control_characters_and_tidies_whitespace():
    assert normalise("a\x00b\u00a0\u00a0c\r\n\r\n\r\n\r\nd  \n e") == "ab c\n\nd\ne"


def test_text_without_content_and_invalid_utf8_are_refused():
    with pytest.raises(ExtractionError, match="no extractable text"):
        extract_text("txt", b"  \n \n")
    with pytest.raises(ExtractionError, match="UTF-8"):
        extract_text("txt", b"\xff\xfe\xfa")


def test_fake_embeddings_are_refused_in_production():
    from types import SimpleNamespace

    from app.services.knowledge_service import build_embeddings
    from rag.embeddings import EmbeddingError

    settings = SimpleNamespace(
        embedding_provider="fake", environment="production", embedding_dimensions=8
    )
    with pytest.raises(EmbeddingError, match="production"):
        build_embeddings(settings)
    settings.environment = "development"
    assert build_embeddings(settings).dimensions == 8
