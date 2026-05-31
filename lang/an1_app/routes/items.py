from fastapi import APIRouter, Query, HTTPException
from fastapi.responses import JSONResponse
from ..models import ItemSummary, ItemDetail
from ..storage.items import load_items, get_merged_items, find_item_by_suttaid, find_item_by_commentary_id
from ..utils.strings import preview_text, construct_sc_url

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

    # Fallback: Query LanceDB sutta_knowledge table
    try:
        from ..retrievers.lance import get_lance_db
        db = get_lance_db()
        if db and "sutta_knowledge" in db.table_names():
            tbl = db.open_table("sutta_knowledge")
            df = tbl.to_pandas()

            from ..utils.strings import normalize_suttaid_an1
            normalized_want = normalize_suttaid_an1(suttaid)

            # Filter rows for this suttaid
            df_filtered = df[df["suttaid"].apply(normalize_suttaid_an1) == normalized_want]
            if not df_filtered.empty:
                sutta_text = ""
                commentary_text = ""
                commentary_id = ""
                sutta_name = ""
                chain = None

                for _, row in df_filtered.iterrows():
                    row_id = str(row.get("id", "")).lower()
                    if "_mcq" in row_id or "_option" in row_id:
                        continue
                    kind = str(row.get("kind", "sutta")).lower()
                    text = str(row.get("text", "")).strip()
                    
                    if "sutta_name" in row:
                        s_name = str(row["sutta_name"]).strip()
                        if s_name:
                            sutta_name = s_name

                    if kind == "commentary":
                        if row_id.endswith("_full") or not commentary_text:
                            commentary_text = text
                            commentary_id = str(row.get("commentary_id", "")).strip()
                    elif kind == "chain":
                        try:
                            import json
                            chain_data = json.loads(text)
                            if isinstance(chain_data, dict):
                                chain = chain_data
                            elif isinstance(chain_data, list):
                                chain = {
                                    "items": chain_data,
                                    "count": len(chain_data),
                                    "is_ordered": False,
                                    "category": ""
                                }
                        except Exception:
                            cleaned = text.strip()
                            if cleaned.startswith("[") and cleaned.endswith("]"):
                                cleaned = cleaned[1:-1]
                            items = [x.strip() for x in cleaned.split(",") if x.strip()]
                            chain = {
                                "items": items,
                                "count": len(items),
                                "is_ordered": False,
                                "category": ""
                            }
                    elif kind == "sutta":
                        if row_id.endswith("_sutta_full"):
                            sutta_text = text
                        elif row_id.endswith("_sc_full") and not sutta_text:
                            sutta_text = text
                        elif not sutta_text:
                            sutta_text = text

                if not commentary_id:
                    commentary_id = "can " + normalized_want

                from ..utils.strings import normalize_commentary_id
                cid = normalize_commentary_id(commentary_id)

                sc_slug = normalized_want.lower().replace(" ", "")
                return ItemDetail(
                    suttaid=normalized_want,
                    sutta=sutta_text,
                    commentry=commentary_text,
                    commentary_id=cid,
                    sc_id=sc_slug,
                    sc_url="No link available",
                    sc_sutta="",
                    aud_file="",
                    aud_start_s=0.0,
                    aud_end_s=0.0,
                    chain=chain,
                    sutta_name=sutta_name
                )
    except Exception as e:
        from ..utils.debug import dbg
        dbg("H1", "routes/items.py:api_item", f"Lance fallback failed: {e}")

    raise HTTPException(status_code=404, detail=f"Sutta not found: {suttaid}")

@router.get("/item_by_commentary_id/{commentary_id}", response_model=ItemDetail)
async def api_item_by_commentary_id(commentary_id: str):
    hit = find_item_by_commentary_id(commentary_id)
    if hit:
        return hit
    raise HTTPException(status_code=404, detail=f"Commentary not found: {commentary_id}")
