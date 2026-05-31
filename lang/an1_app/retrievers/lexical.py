import re
from typing import List, Tuple
from ..models import Chunk, ItemDetail
from ..storage.items import get_merged_items, load_items
from ..utils.strings import tokenize_query, preview_text

_STOPWORDS = frozenset(
    "a an and are as at be but by do for from get got has have he her him his how "
    "if in into is it its just me my no nor not now of on or our out own she so "
    "some than that the their them then there these they this those through to too "
    "very was we were what when where which who will with would you your".split()
)

def lexical_score(query: str, text: str) -> int:
    q = (query or "").strip().lower()
    if not q or not text: return 0
    t = text.lower()
    score = 0
    if len(q) <= 60 and q in t:
        score += 100
    tokens = tokenize_query(q, _STOPWORDS)
    if tokens:
        matched = sum(1 for tok in tokens if tok in t)
        score += int((matched / len(tokens)) * 20)
    return score

def retrieve_lexical(query: str, k: int, book: str = "all") -> List[Chunk]:
    items = load_items(book) if book != "all" else get_merged_items()
    scored: List[Tuple[int, str, str, ItemDetail]] = []

    for it in items:
        # Score sutta
        s_sutta = lexical_score(query, f"{it.suttaid}\n{it.sutta}")
        if s_sutta > 0:
            scored.append((s_sutta, it.suttaid, "sutta", it))
        # Score commentary
        if it.commentry:
            s_comm = lexical_score(query, f"{it.commentary_id}\n{it.commentry}")
            if s_comm > 0:
                scored.append((s_comm, it.suttaid, "commentary", it))

    scored.sort(key=lambda x: -x[0])

    out = []
    for score, sid, kind, it in scored[:k*2]:
        text = f"SUTTA:\n{it.sutta}" if kind == "sutta" else f"TEACHER COMMENTARY:\n{it.commentry}"
        out.append(Chunk(
            source="lexical_fallback",
            suttaid=it.suttaid,
            commentary_id=it.commentary_id,
            kind=kind,
            text=preview_text(text),
            distance=None
        ))
    return out[:k]
