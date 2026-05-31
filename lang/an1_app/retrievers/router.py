from typing import List, Any
from .chroma import retrieve_chroma
from .lexical import retrieve_lexical
from ..models import Chunk
from ..utils.processing import dedupe_chunks, inject_pair_both_ways

def retrieve_hybrid(query: str, k: int, book: str = "all", embed_model: Any = None) -> List[Chunk]:
    """Routes query to appropriate backends and merges results."""

    # Decide which books to search
    books_to_search = ["an1", "an2", "an3"] if book == "all" else [book]

    candidates: List[Chunk] = []

    # 1. Try Vector Search (Chroma)
    if embed_model:
        for b in books_to_search:
            try:
                # Divide K by number of books for a balanced seed
                k_per_book = max(1, k // len(books_to_search))
                candidates.extend(retrieve_chroma(embed_model, query, k_per_book, b))
            except Exception:
                continue

    # 2. Always supplement with Lexical search for robustness (matches original's boost)
    try:
        candidates.extend(retrieve_lexical(query, k, book))
    except Exception:
        pass

    # 3. Post-process
    # Original logic uses inject_pair_both_ways for final selection
    return inject_pair_both_ways(candidates[:k], candidates, cap=14)
