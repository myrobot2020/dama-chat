import os
from typing import Annotated, Optional
from fastapi import APIRouter, Request, Header, HTTPException, Query
from fastapi.responses import JSONResponse, FileResponse
from ..settings import settings
from ..auth.deps import require_api_user
from ..retrievers.chroma import get_collection

# Root imports
import an1_build_index as an1_build
import an1_vertex_core as vx

router = APIRouter()

def _collection_count_safe(book: str) -> int:
    try:
        col = get_collection(book)
        return int(col.count()) if col else 0
    except Exception:
        return 0

@router.get("/index_status")
async def api_index_status():
    if vx.an1_vertex_enabled():
        try:
            # Note: ensure_bundle_loaded needs persist_dir.
            # In monolith it was PERSIST_DIR (root/rag_index_an1)
            b = vx.ensure_bundle_loaded(settings.CHROMA_AN1_DIR.parent)
            rows = vx.bundle_chunk_rows(b)
            n = len(rows)
            # Simplified chunk counts for status
            return {
                "exists": n > 0,
                "count": n,
                "mode": "vertex",
                "build": settings.BUILD_ID
            }
        except Exception as e:
            return {"exists": False, "mode": "vertex", "error": str(e)}

    c1 = _collection_count_safe("an1")
    c2 = _collection_count_safe("an2")
    c3 = _collection_count_safe("an3")
    return {
        "exists": bool(c1 > 0 or c2 > 0 or c3 > 0),
        "count": c1,
        "an2_count": c2,
        "an3_count": c3,
        "mode": "local_chroma",
        "build": settings.BUILD_ID
    }

@router.post("/build")
async def api_build(
    request: Request,
    book: str = Query("all"),
    authorization: Annotated[Optional[str], Header()] = None
):
    require_api_user(request, authorization)
    b = (book or "all").strip().lower()

    try:
        if vx.an1_vertex_enabled():
            from an1_build_vertex_bundle import write_vertex_corpus
            an1_build.build_an2_index()
            an1_build.build_an3_index()
            corpus_dir = settings.CHROMA_AN1_DIR.parent / "vertex_corpus"
            write_vertex_corpus(corpus_dir)
            vx.invalidate_bundle_cache()
            return {"ok": True}

        if b == "an3": an1_build.build_an3_index()
        elif b == "an2": an1_build.build_an2_index()
        elif b == "an1": an1_build.build_an1_index()
        else:
            if settings.AN2_JSON.exists(): an1_build.build_an2_index()
            if settings.AN3_JSON.exists(): an1_build.build_an3_index()

        return {"ok": True, "collection_count": _collection_count_safe(b if b != "all" else "an1")}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/assets/gong.mp3", include_in_schema=False)
def serve_gong_mp3():
    # Use settings to find gong
    gong_path = settings.BASE_DIR / "freesound_community-gong-79191.mp3"
    if not gong_path.is_file():
        # Fallback to temp_gong.wav logic from monolith if needed
        gong_path = settings.BASE_DIR / "temp_gong.wav"

    if not gong_path.is_file():
        raise HTTPException(status_code=404, detail="gong asset missing")

    media_type = "audio/mpeg" if str(gong_path).endswith(".mp3") else "audio/wav"
    return FileResponse(gong_path, media_type=media_type, filename="gong.mp3")
