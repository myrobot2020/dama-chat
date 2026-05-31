from fastapi import APIRouter, Depends, HTTPException
from ..models import QueryRequest, QueryResponse
from ..rag import run_rag
from ..dependencies import get_embed_model

router = APIRouter()

@router.post("/query", response_model=QueryResponse)
async def api_query(req: QueryRequest, embed_model = Depends(get_embed_model)):
    try:
        chunks, answer = run_rag(req, embed_model)
        return QueryResponse(chunks=chunks, answer=answer, used_llm=req.use_llm)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
