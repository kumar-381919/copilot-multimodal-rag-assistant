import os
from typing import List
from app.services.llm_service import LLMService
from app.services.vector_service import VectorService

import importlib

def _import_optional(name):
    try:
        return importlib.import_module(name)
    except Exception:
        return None

docx = _import_optional('docx')
pdfplumber = _import_optional('pdfplumber')
pd = _import_optional('pandas')


def _read_txt(path: str) -> str:
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        return f.read()


def _read_docx(path: str) -> str:
    if docx is None:
        return ''
    d = docx.Document(path)
    return '\n'.join(p.text for p in d.paragraphs)


def _read_pdf(path: str) -> str:
    if pdfplumber is None:
        return ''
    text = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text.append(page.extract_text() or '')
    return '\n'.join(text)


def _read_table(path: str) -> str:
    if pd is None:
        return ''
    try:
        df = pd.read_csv(path)
    except Exception:
        try:
            df = pd.read_excel(path)
        except Exception:
            return ''
    return df.to_csv(index=False)


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    tokens = text.split()
    chunks = []
    i = 0
    while i < len(tokens):
        chunk = ' '.join(tokens[i:i+chunk_size])
        chunks.append(chunk)
        i += chunk_size - overlap
    return chunks


class IngestService:
    def __init__(self):
        self.llm = LLMService()
        self.vs = VectorService()

    def ingest_file(self, file_path: str, collection_name: str = 'default') -> int:
        ext = os.path.splitext(file_path)[1].lower()
        if ext in ('.txt', '.md'):
            text = _read_txt(file_path)
        elif ext in ('.docx', '.doc'):
            text = _read_docx(file_path)
        elif ext == '.pdf':
            text = _read_pdf(file_path)
        elif ext in ('.csv', '.xlsx'):
            text = _read_table(file_path)
        else:
            text = ''

        if not text:
            return 0

        chunks = chunk_text(text)
        embeddings = self.llm.embed(chunks)
        ids = [f"{os.path.basename(file_path)}-{i}" for i in range(len(chunks))]
        metadatas = [{'source': file_path, 'chunk': i} for i in range(len(chunks))]
        self.vs.add_documents(collection_name, ids, embeddings, metadatas, chunks)
        return len(chunks)
