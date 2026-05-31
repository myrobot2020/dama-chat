import lancedb
import time
from typing import Any, List, Optional
from ..settings import settings
from ..models import Chunk
from ..utils.debug import dbg

_db = None

def get_lance_db():
    global _db
    if _db is None:
        if not settings.LANCE_DB_PATH.exists():
            dbg("H1", "lance.py", f"LanceDB directory missing: {settings.LANCE_DB_PATH}")
            return None
        try:
            _db = lancedb.connect(str(settings.LANCE_DB_PATH))
        except Exception as e:
            dbg("H1", "lance.py", f"Failed to connect to LanceDB: {e}")
            return None
    return _db

def retrieve_lance(
    query: str,
    k: int,
    embed_model: Any = None,
    q_emb: Optional[List[float]] = None,
    allowed_layers: Optional[List[str]] = None
) -> List[Chunk]:
    """Retrieves from the sutta_knowledge table in LanceDB."""
    start_t = time.time()
    db = get_lance_db()
    if not db:
        return []

    try:
        if "sutta_knowledge" not in db.table_names():
            dbg("H2", "lance.py", "sutta_knowledge table not found in LanceDB")
            return []

        tbl = db.open_table("sutta_knowledge")

        # Ensure we have an embedding
        if q_emb is None and embed_model is not None:
            q_emb = embed_model.encode([query])[0].tolist()

        if q_emb is None:
            dbg("H1", "lance.py", "No embedding available for Lance search")
            return []

        # Vector search (fetch extra rows to account for filtered MCQs/layers)
        fetch_limit = max(k * 4, 150)
        results = tbl.search(q_emb).limit(fetch_limit).to_pandas()

        from ..utils.strings import normalize_suttaid_an1, normalize_commentary_id

        chunks = []
        for _, row in results.iterrows():
            # Skip generated MCQ quiz questions
            row_id = str(row.get("id", "")).lower()
            if "_mcq" in row_id:
                continue

            # Epistemic Layer Filtering
            epistemic_layer = str(row.get("epistemic_layer", "derivative")).strip().lower()
            if allowed_layers is not None:
                allowed_norm = [l.lower() for l in allowed_layers]
                if epistemic_layer not in allowed_norm:
                    continue

            # Cap at k chunks
            if len(chunks) >= k:
                break

            # 1. Map and Normalize Metadata
            raw_sid = str(row.get("suttaid", "")).strip()
            kind = str(row.get("kind", "sutta")).lower()
            vid = "" # No vid column exists in damalance schema

            # Canonical IDs (AN 5.22.213)
            sid = normalize_suttaid_an1(raw_sid)
            raw_cid = str(row.get("commentary_id", "")).strip()
            if not raw_cid:
                raw_cid = "can " + raw_sid
            cid = normalize_commentary_id(raw_cid)

            # 2. Reconstruct Gold Standard Text Format
            # This is the "magic" that makes citations and pairing work
            raw_text = str(row.get("text", "")).strip()

            if kind == "commentary":
                formatted_text = f"TEACHER COMMENTARY:\n{raw_text}"
            else:
                formatted_text = f"SUTTA:\n{raw_text}"

            # 3. Build Chunk
            source = "damalance"
            if vid:
                source += f" (vid:{vid})"

            chunks.append(Chunk(
                source=source,
                suttaid=sid,
                commentary_id=cid,
                kind=kind,
                book=str(row.get("book", "all")).strip(),
                distance=float(row.get("_distance", 1.0)),
                text=formatted_text,
                epistemic_layer=epistemic_layer
            ))

        duration = time.time() - start_t
        if duration > 0.5:
            dbg("H4", "lance.py", f"Slow Lance search: {duration:.2f}s")

        return chunks

    except Exception as e:
        dbg("H1", "lance.py", f"Lance search failed: {e}")
        return []
