import threading
from typing import Optional
from .utils.debug import dbg

_embed_model = None
_lock = threading.RLock()

def get_embed_model():
    global _embed_model
    if _embed_model is None:
        with _lock:
            if _embed_model is None:
                try:
                    from sentence_transformers import SentenceTransformer
                    dbg("H5", "dependencies.py", "Loading embedding model")
                    _embed_model = SentenceTransformer("all-MiniLM-L6-v2")
                except Exception as e:
                    dbg("H1", "dependencies.py", "Failed to load model", {"error": str(e)})
                    return None
    return _embed_model
