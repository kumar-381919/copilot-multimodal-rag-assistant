import os
import math
import importlib
from typing import List, Dict, Any

_has_chroma = False

CHROMA_DIR = os.getenv('CHROMA_DB_DIR', './chroma_db')


class InMemoryCollection:
    def __init__(self):
        self.ids = []
        self.embeddings = []
        self.metadatas = []
        self.documents = []

    def add(self, ids, embeddings, metadatas, documents):
        self.ids.extend(ids)
        self.embeddings.extend(embeddings)
        self.metadatas.extend(metadatas)
        self.documents.extend(documents)

    def query(self, query_embeddings, n_results=4):
        # single query vector expected
        q = query_embeddings[0]
        scores = []
        for emb in self.embeddings:
            # cosine similarity
            num = sum(a*b for a, b in zip(q, emb))
            denom = math.sqrt(sum(a*a for a in q)) * math.sqrt(sum(b*b for b in emb))
            sim = num/denom if denom else 0.0
            scores.append(sim)
        # get top n
        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:n_results]
        results = {'ids': [], 'distances': [], 'metadatas': [], 'documents': []}
        for idx, score in ranked:
            results['ids'].append(self.ids[idx])
            results['distances'].append(score)
            results['metadatas'].append(self.metadatas[idx])
            results['documents'].append(self.documents[idx])
        return results


class VectorService:
    def __init__(self):
        # Try to configure chromadb at runtime to avoid import-time failures when package missing
        try:
            # Import chromadb dynamically to avoid static import errors
            chroma_mod = importlib.import_module('chromadb')
            chroma_cfg = importlib.import_module('chromadb.config')
            Client = getattr(chroma_mod, 'Client', None)
            Settings = getattr(chroma_cfg, 'Settings', None)
            if Client and Settings:
                settings = Settings(chroma_db_impl="duckdb+parquet", persist_directory=CHROMA_DIR)
                self.client = Client(settings=settings)
                self._mode = 'chroma'
                globals()['_has_chroma'] = True
            else:
                self.client = {}
                self._mode = 'memory'
        except Exception:
            self.client = {}
            self._mode = 'memory'

    def create_collection(self, name: str):
        if self._mode == 'chroma':
            return self.client.create_collection(name)
        else:
            col = InMemoryCollection()
            self.client[name] = col
            return col

    def add_documents(self, collection_name: str, ids: List[str], embeddings: List[List[float]], metadatas: List[Dict[str, Any]], documents: List[str]):
        if self._mode == 'chroma':
            col = self.client.get_collection(collection_name)
            col.add(ids=ids, embeddings=embeddings, metadatas=metadatas, documents=documents)
        else:
            col = self.client.get(collection_name)
            if not col:
                col = self.create_collection(collection_name)
            col.add(ids=ids, embeddings=embeddings, metadatas=metadatas, documents=documents)

    def query(self, collection_name: str, query_embeddings: List[List[float]], n_results: int = 4):
        if self._mode == 'chroma':
            col = self.client.get_collection(collection_name)
            return col.query(query_embeddings=query_embeddings, n_results=n_results)
        else:
            col = self.client.get(collection_name)
            if not col:
                return {'ids': [], 'distances': [], 'metadatas': [], 'documents': []}
            return col.query(query_embeddings=query_embeddings, n_results=n_results)
