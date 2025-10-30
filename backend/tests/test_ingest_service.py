from app.services.ingest_service import IngestService
import os


def test_ingest_sample_files():
    svc = IngestService()
    # knowledge_base lives at the repository root (two levels up from backend/tests)
    kb = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'knowledge_base'))
    # ingest sample files (should exist in repo)
    count = svc.ingest_file(os.path.join(kb, 'product_docs', 'product_overview.md'))
    assert count > 0
