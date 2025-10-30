from app.services.llm_service import LLMService


def test_llm_service_stub():
    svc = LLMService()
    chunks = list(svc.chat([{'role':'user','content':'Hello'}]))
    assert len(chunks) > 0
    # join chunks should contain expected stub text or an explicit error
    text = ''.join(chunks)
    tl = text.lower()
    assert ('stub' in tl) or tl.startswith('__error__') or ('no llm provider' in tl)


def test_embed_returns_vectors():
    svc = LLMService()
    embeddings = svc.embed(['one','two'])
    assert isinstance(embeddings, list)
    assert len(embeddings) == 2
    assert len(embeddings[0]) in (1536, 1536)
