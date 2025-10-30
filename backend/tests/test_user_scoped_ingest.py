from app.services.ingest_service import IngestService
from app.services.rag_service import RagService
import os


def make_fake_user_payload(uid='user123'):
    return {'user_id': uid, 'display_id': 'tester'}


def test_user_scoped_ingest_and_query():
    ing = IngestService()
    rag = RagService()

    kb = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'knowledge_base'))
    file_path = os.path.join(kb, 'product_docs', 'product_overview.md')

    user1 = make_fake_user_payload('u1')
    user2 = make_fake_user_payload('u2')

    coll1 = f"user_{user1['user_id']}_default"
    coll2 = f"user_{user2['user_id']}_default"

    count1 = ing.ingest_file(file_path, coll1)
    count2 = ing.ingest_file(file_path, coll2)
    assert count1 > 0 and count2 > 0

    # Query each user's collection
    out1 = ''.join(list(rag.query('product overview', collection=coll1)))
    out2 = ''.join(list(rag.query('product overview', collection=coll2)))
    assert out1
    assert out2
    # ensure outputs are strings and non-empty; they may be identical since same content but stored separately
