"""Evidence cards link to a console page, so that page has to exist."""

from pathlib import Path

CONSOLE = Path(__file__).resolve().parents[2] / "frontend" / "app" / "(dashboard)"


def test_the_pages_behind_view_source_article_exist():
    # rag/retriever.py links articles to /knowledge/<id> and uploads to /knowledge/documents/<id>.
    assert (CONSOLE / "knowledge" / "[id]" / "page.tsx").is_file()
    assert (CONSOLE / "knowledge" / "documents" / "[id]" / "page.tsx").is_file()
