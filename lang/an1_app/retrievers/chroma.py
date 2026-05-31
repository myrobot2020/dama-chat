import chromadb
from chromadb.config import Settings
from typing import Any, Dict, List, Optional
from ..settings import settings
from ..models import Chunk
from ..utils.debug import dbg

_client_cache: Dict[str, chromadb.PersistentClient] = {}
_collection_cache: Dict[str, Any] = {}

def get_collection(book: str = "an1"):
    b = book.strip().lower()
    if b not in ("an1", "an2", "an3"): b = "an1"

    if b in _collection_cache:
        return _collection_cache[b]

    path_map = {
        "an1": (settings.CHROMA_AN1_DIR, "an1_sutta"),
        "an2": (settings.CHROMA_AN2_DIR, "an2_sutta"),
        "an3": (settings.CHROMA_AN3_DIR, "an3_sutta")
    }
    pdir, col_name = path_map[b]
    pdir_str = str(pdir)

    if pdir_str not in _client_cache:
        _client_cache[pdir_str] = chromadb.PersistentClient(
            path=pdir_str,
            settings=Settings(anonymized_telemetry=False)
        )

    client = _client_cache[pdir_str]
    col = client.get_collection(col_name)
    _collection_cache[b] = col
    return col

def retrieve_chroma(embed_model: Any, query: str, k: int, book: str = "an1") -> List[Chunk]:
    col = get_collection(book)
    q_emb = embed_model.encode([query])[0].tolist()

    results = col.query(
        query_embeddings=[q_emb],
        n_results=k,
        include=["documents", "metadatas", "distances"]
    )

    out = []
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    dists = results.get("distances", [[]])[0]

    for doc, meta, dist in zip(docs, metas, dists):
        out.append(Chunk(
            source=str(meta.get("source", "")),
            suttaid=str(meta.get("suttaid", "")),
            commentary_id=str(meta.get("commentary_id", "")),
            kind=str(meta.get("kind", "")),
            book=book,
            distance=float(dist) if dist is not None else None,
            text=str(doc)
        ))
    return out
