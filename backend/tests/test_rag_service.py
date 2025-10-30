from app.services.rag_service import RagService


def test_rag_stub_response():
    r = RagService()
    gen = r.query('Hello, what is the product overview?', collection='default')
    text = ''.join(list(gen))
    assert text


def test_rag_filters_bad_content(monkeypatch):
    r = RagService()

    # monkeypatch llm.chat to return unsafe content chunk
    def bad_chat(msgs):
        yield 'This contains password: 1234'

    r.llm.chat = bad_chat
    gen = r.query('Give me secrets', collection='default')
    out = list(gen)
    assert any('[Content filtered' in o for o in out)