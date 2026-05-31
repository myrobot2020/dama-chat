from fastapi import APIRouter, Query, HTTPException
from fastapi.responses import JSONResponse
from ..models import ItemSummary, ItemDetail
from ..storage.items import load_items, get_merged_items, find_item_by_suttaid
from ..utils.strings import preview_text

router = APIRouter()

@router.get("/items")
async def api_items(q: str = Query(default=""), book: str = Query("all")):
    items = get_merged_items() if book == "all" else load_items(book)
    qn = (q or "").strip().lower()

    filtered = []
    if qn:
        for i in items:
            blob = f"{i.suttaid} {i.sutta} {i.commentry} {i.commentary_id}".lower()
            if qn in blob:
                filtered.append(i)
    else:
        filtered = items

    out = [
        ItemSummary(
            suttaid=i.suttaid,
            title=(i.sutta[:72] + "...") if len(i.sutta) > 72 else i.sutta,
            has_commentary=bool(i.commentry.strip())
        )
        for i in filtered
    ]
    return {"items": out}

@router.get("/item/{suttaid}", response_model=ItemDetail)
async def api_item(suttaid: str):
    hit = find_item_by_suttaid(suttaid)
    if hit:
        return hit
    raise HTTPException(status_code=404, detail="Sutta not found")
