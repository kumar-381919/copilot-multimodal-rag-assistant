from app import create_app
from app.utils.jwt_utils import create_jwt


def test_rag_query_forwards_error(monkeypatch):
    app = create_app()
    client = app.test_client()

    # create naive test token
    token = create_jwt({'user_id': 'testuser', 'display_id': 'tester'})

    # monkeypatch RagService.query to emit an error chunk
    def fake_query(self, query, collection='default', top_k=3):
        yield '__ERROR__:TestErr:Simulated failure in backend'

    monkeypatch.setattr('app.services.rag_service.RagService.query', fake_query)

    headers = {'Authorization': f'Bearer {token}'}
    resp = client.post('/api/chat/rag/query', json={'query': 'hi there'}, headers=headers)
    assert resp.status_code == 200
    data = resp.get_data(as_text=True)
    # SSE format should include data: __ERROR__
    assert '__ERROR__' in data
    assert 'Simulated failure' in data
