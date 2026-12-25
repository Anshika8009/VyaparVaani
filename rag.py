import os
import re
import numpy as np
import faiss
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

# Lightweight multilingual model (Hindi + English + Hinglish friendly)
_MODEL = None
_INDEX = None
_CHUNKS = []

def _load_chunks(folder: str = "docs", chunk_size: int = 450):
    chunks = []
    if not os.path.exists(folder):
        return chunks

    for filename in os.listdir(folder):
        path = os.path.join(folder, filename)
        if filename.endswith(".txt"):
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            for part in content.split("\n\n"):
                part = part.strip()
                if part:
                    chunks.append(f"[{filename}] {part}")

        elif filename.endswith(".pdf"):
            reader = PdfReader(path)
            for page_num, page in enumerate(reader.pages, start=1):
                text = (page.extract_text() or "").strip()
                text = re.sub(r"\s+", " ", text)
                # Split long PDF pages into clean overlapping chunks
                for i in range(0, len(text), chunk_size):
                    piece = text[i : i + chunk_size].strip()
                    if len(piece) > 40:
                        chunks.append(f"[{filename} | Page {page_num}] {piece}")
    return chunks

def _build_index(folder: str = "docs"):
    global _MODEL, _INDEX, _CHUNKS
    if _INDEX is not None:
        return

    _CHUNKS = _load_chunks(folder)
    if not _CHUNKS:
        return

    if _MODEL is None:
        _MODEL = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")

    embeddings = _MODEL.encode(_CHUNKS, convert_to_numpy=True).astype("float32")
    faiss.normalize_L2(embeddings)

    _INDEX = faiss.IndexFlatIP(embeddings.shape[1])
    _INDEX.add(embeddings)

def search_fssai_docs(query: str, folder: str = "docs", top_k: int = 2):
    """
    Semantic vector search over .txt and .pdf files inside docs/.
    Same function name so app.py doesn't need any changes!
    """
    if not query.strip():
        return []

    _build_index(folder)
    if _INDEX is None or not _CHUNKS:
        return []

    q_emb = _MODEL.encode([query], convert_to_numpy=True).astype("float32")
    faiss.normalize_L2(q_emb)
    scores, indices = _INDEX.search(q_emb, min(top_k, len(_CHUNKS)))

    results = []
    for idx in indices[0]:
        if idx >= 0:
            results.append(_CHUNKS[idx])
    return results