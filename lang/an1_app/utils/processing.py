import re
from typing import List, Set, Tuple
from ..models import Chunk

def dedupe_chunks(chunks: List[Chunk]) -> List[Chunk]:
    seen = set()
    out = []
    for c in chunks:
        # Dedupe by source, ID, and a bit of text
        key = (c.source, c.suttaid, (c.kind or "").lower(), c.text[:100])
        if key not in seen:
            seen.add(key)
            out.append(c)
    return out

def inject_pair_both_ways(top: List[Chunk], pool: List[Chunk], cap: int = 14) -> List[Chunk]:
    """If we have a sutta, pull its commentary (and vice versa) from the candidate pool."""
    merged = dedupe_chunks(list(top))

    # We do two passes to ensure we catch pairs of pairs if needed
    for _ in range(2):
        sids = {c.suttaid for c in merged if c.suttaid}
        have = {(c.suttaid, (c.kind or "").lower()) for c in merged if c.suttaid}

        for sid in sids:
            for kind_need in ("commentary", "sutta"):
                if (sid, kind_need) in have: continue

                for c in pool:
                    if c.suttaid == sid and (c.kind or "").lower() == kind_need:
                        merged.append(c)
                        break
        merged = dedupe_chunks(merged)

    return merged[:cap]

def extract_body_from_chunk(text: str, kind: str) -> str:
    """Removes the 'SUTTA:' or 'TEACHER COMMENTARY:' headers for cleaner LLM context."""
    t = str(text or "")
    k = str(kind or "").strip().lower()
    if k == "commentary":
        for head in ["TEACHER COMMENTARY:\n", "TEACHER COMMENTARY:"]:
            if head in t:
                return t.split(head, 1)[1].strip()
    else:
        for head in ["SUTTA:\n", "SUTTA:"]:
            if head in t:
                return t.split(head, 1)[1].strip()
    return t.strip()
