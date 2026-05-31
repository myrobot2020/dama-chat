from .observability import trace_async
import re
import json
from pathlib import Path
from typing import Any, List, Tuple, Set, Dict, Optional
from .models import Chunk, QueryRequest
from .retrievers.router import retrieve_hybrid, IndexMissingError
from .retrievers.chroma import lexical_score_local
from .llm_clients.factory import get_llm_client
from .utils.processing import dedupe_chunks, extract_body_from_chunk
from .utils.citations import get_allowlists_from_chunks, get_illegal_citations, norm_an_ref, norm_can_ref
from .utils.debug import dbg
from .utils.strings import is_chat_only_message
from .settings import settings

# Short reply for greetings / smalltalk
CHAT_ONLY_REPLY = (
    "Hi there. Ask anything about the AN teachings (suttas, commentary, or themes), "
    "or click an (AN …) or (cAN …) citation in an answer to open the full text in Reference."
)

def load_rag_config() -> dict:
    """Helper to dynamically load RAG config from JSON (ensures zero code rewriting)."""
    # Look in settings data directory first, then root of repository
    path = settings.DATA_DIR / "rag_config.json"
    if not path.is_file():
        path = Path(__file__).resolve().parent.parent.parent / "rag_config.json"
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        # Immutable system baseline fallback to prevent crash
        return {
            "retrieval": {
                "k": 3,
                "similarity_threshold": 0.85,
                "commentary_ratio": 0.5,
                "lexical_boost_weight": 1.0
            },
            "generation": {
                "quote_max_words": 25,
                "prompt_variant": "zero_trust_strict",
                "prompts": {
                    "zero_trust_strict": "You are a strict, medical/legal-grade language extraction engine..."
                }
            }
        }

def _chunks_for_llm_paired_by_suttaid(chunks: List[Chunk], max_n: int = 10) -> List[Chunk]:
    """Walk suttaids in retrieval order; for each id emit sutta then commentary (MATCH MONOLITH)."""
    chunks = dedupe_chunks(chunks)
    if not chunks: return []
    by_sid: Dict[str, List[Chunk]] = {}
    order: List[str] = []
    for c in chunks:
        sid = (c.suttaid or "").strip()
        if not sid: continue
        if sid not in by_sid:
            by_sid[sid] = []; order.append(sid)
        by_sid[sid].append(c)

    out: List[Chunk] = []
    for sid in order:
        grp = by_sid[sid]
        sut = [x for x in grp if (x.kind or "").lower() == "sutta"]
        comm = [x for x in grp if (x.kind or "").lower() == "commentary"]
        seq = sut[:1] + comm[:2] # Monolith logic
        for x in seq:
            if len(out) >= max_n: return out
            out.append(x)

    seen = {(x.suttaid, (x.kind or "").lower(), x.text[:80]) for x in out}
    for c in chunks:
        key = (c.suttaid, (c.kind or "").lower(), c.text[:80])
        if key in seen or len(out) >= max_n: continue
        seen.add(key)
        out.append(c)
    return out[:max_n]

def _format_llm_passage(idx: int, c: Chunk) -> str:
    bk = (getattr(c, "book", None) or "").strip()
    book_part = f"book: {bk} | " if bk else ""
    layer = (getattr(c, "epistemic_layer", None) or "derivative").lower()
    return f"### Scripture Reference: {c.suttaid or c.commentary_id}\n[Layer: {layer} | {book_part}kind: {c.kind or '-'}]\n{c.text}"

def _llm_vertex_mixed_blocks(
    query: str,
    balanced: List[Chunk],
    *,
    allowed_an: Optional[Set[str]] = None,
    allowed_can: Optional[Set[str]] = None,
    extra_user_instructions: str = "",
) -> Tuple[str, str]:
    numbered = "\n\n".join(_format_llm_passage(i + 1, c) for i, c in enumerate(balanced))
    system = (
        "You are a friendly, conversational assistant answering from the sutta and teacher commentary passages below.\n"
        "- kind 'sutta' / 'commentary': cite with (AN …) and (cAN …); ground each citation in the matching passage.\n"
        "- kind 'chain': conceptual link labels (study aid), not scripture; never quote CHAIN lines as the Buddha’s words.\n\n"
        "DISPLAY: Keep the chat answer short. Do NOT paste long sutta or commentary blocks. Paraphrase; optional at most one short quoted phrase per cited id (roughly ≤25 words) only if essential.\n\n"
        "STRICT RULES:\n"
        "1. Ground every citation in the actual text of the matching passage. Never apply (cAN …) to sutta-only ideas, or (AN …) to commentary-only ideas.\n"
        "2. Only cite IDs from the ALLOWED CITATIONS list below. If an ID is not on the list, you must not cite it.\n"
        "3. Do not invent facts, outside knowledge, or guess. If nothing in the provided PASSAGES answers the question, state: "
        "\"The provided excerpts do not contain information to answer this question.\"\n"
        "4. Do not refer to excerpt numbers or passage headers in your final response.\n"
        "5. Do NOT include or generate a 'CHAIN:' section or any chain themes in your response unless kind 'chain' is explicitly present in the provided PASSAGES."
    )
    allow = ""
    if allowed_an or allowed_can:
        allow = "\n\nALLOWED CITATIONS (strict):\n"
        if allowed_an: allow += " - AN: " + ", ".join(sorted(allowed_an)) + "\n"
        if allowed_can: allow += " - cAN: " + ", ".join(sorted(allowed_can)) + "\n"
        allow += "Only cite IDs from this list. If an ID is not listed, you must not cite it.\n"
    extra = ("\n\n" + extra_user_instructions.strip()) if (extra_user_instructions or "").strip() else ""
    user = (
        f"Question: {query}\n\nPASSAGES (headers for you only):\n{numbered}\n\n"
        "Answer concisely with correct (AN …)/(cAN …) citations; use CHAIN only as non-quoted context when present."
        f"{allow}{extra}"
    )
    return system, user

def _extract_target_sutta(query: str) -> Optional[str]:
    # Match patterns like AN X.Y.Z or cAN X.Y.Z
    m = re.search(r"\b(?:c?AN)\s*(\d+(?:\.\d+)*)\b", query, re.I)
    if m:
        return f"AN {m.group(1)}"
    return None

def build_rich_prompt(query: str, balanced: List[Chunk], book: str = "all", allowed_an=None, allowed_can=None, extra_instr="") -> Tuple[str, str]:
    """Construction of system and user blocks for the RAG pipeline."""
    numbered = "\n\n".join(_format_llm_passage(i + 1, c) for i, c in enumerate(balanced))

    cfg = load_rag_config()
    variant = cfg["generation"].get("prompt_variant", "zero_trust_strict")
    system = cfg["generation"]["prompts"].get(variant, cfg["generation"]["prompts"]["zero_trust_strict"])

    allow = ""
    if allowed_an or allowed_can:
        allow = "\n\nALLOWED CITATIONS (Strictly use these numeric IDs only):\n"
        if allowed_an: allow += " - AN: " + ", ".join(sorted(allowed_an)) + "\n"
        if allowed_can: allow += " - cAN: " + ", ".join(sorted(allowed_can)) + "\n"
        allow += "Only cite IDs from this list. If an ID is not listed, do not cite it.\n"

    extra = ("\n\n" + extra_instr.strip()) if (extra_instr or "").strip() else ""
    user = (
        f"Question: {query}\n\nPASSAGES (for your reference only):\n{numbered}\n\n"
        "Provide a grounded, direct answer using the allowed numeric (AN …) and (cAN …) citations."
        f"{allow}{extra}"
    )
    return system, user

@trace_async
async def run_rag(req: QueryRequest, embed_model: Any = None) -> Tuple[List[Chunk], str]:
    if is_chat_only_message(req.question):
        return [], CHAT_ONLY_REPLY

    # Force LLM if Vertex is configured
    from .llm_clients.factory import get_llm_client
    if settings.DAMA_LLM.lower() in ("vertex", "gemini", "gcp"):
        req.use_llm = True

    # Load dynamic parameters from config
    cfg = load_rag_config()
    k_val = cfg["retrieval"].get("k", 3)
    similarity_thresh = cfg["retrieval"].get("similarity_threshold", 0.85)

    # 1. Retrieval Firewall (Hard Constraint & Dynamic Override)
    target_sutta = _extract_target_sutta(req.question)
    try:
        if target_sutta:
            # Enforce max_k <= 3 & strict single-source isolation
            req.k = min(k_val, 3)
            raw_chunks = await retrieve_hybrid(req.question, req.k, req.book, embed_model)
            chunks = [c for c in raw_chunks if c.suttaid and norm_an_ref(c.suttaid) == target_sutta]
            # Safety fallback in case retrieval returned zero candidates for the specific ID
            if not chunks:
                chunks = raw_chunks[:req.k]
        else:
            req.k = k_val
            raw_chunks = await retrieve_hybrid(req.question, req.k, req.book, embed_model)
            # Filter by similarity threshold (similarity = 1.0 - distance)
            chunks = [c for c in raw_chunks if c.distance is None or (1.0 - c.distance) >= similarity_thresh]
            if not chunks:
                chunks = raw_chunks[:1] # Keep at least one baseline context to prevent total empty RAG search
    except IndexMissingError as e:
        dbg("H1", "rag.py", str(e)); return [], str(e)
    except Exception as e:
        dbg("H1", "rag.py", f"Retrieval failed: {e}"); return [], f"Retrieval error: {e}"

    if not req.use_llm: return chunks, ""

    # 2. EXACT MONOLITH context filtering (Dedupe + pairing)
    llm_chunks = _chunks_for_llm_paired_by_suttaid(chunks, max_n=10)

    # 2.5 Epistemic Refusal Scorer Gate
    has_l0_relevant = False
    has_l1_relevant = False

    for c in llm_chunks:
        layer = (getattr(c, "epistemic_layer", None) or "derivative").lower()
        lex_score = lexical_score_local(req.question, c.text)
        sem_similarity = (1.0 - c.distance) if c.distance is not None else 0.0
        
        # A chunk is considered relevant if it has decent lexical match or high vector similarity
        is_relevant = (lex_score >= 15.0) or (sem_similarity >= 0.40)
        
        if layer == "canonical" and is_relevant:
            has_l0_relevant = True
        elif layer == "commentary" and is_relevant:
            has_l1_relevant = True

    # If neither Layer 0 nor Layer 1 is relevant, trigger strict refusal immediately!
    if not has_l0_relevant and not has_l1_relevant:
        dbg("H2", "rag.py", f"Refusal Scorer Gate: Neither Layer 0 nor Layer 1 has relevant chunks for query: '{req.question}'. Refusing.")
        return [], "This query is not supported by the retrieved canonical or traditional commentary texts."

    # Dynamic labeling / extra instructions for Layer 1 only support
    extra_instructions = ""
    if not has_l0_relevant and has_l1_relevant:
        extra_instructions = (
            "\n\n[INSTRUCTION FOR ANSWER LABELING]\n"
            "There is no direct canonical scripture (Layer 0) answering this question, but traditional commentary (Layer 1) provides the explanation. "
            "Clearly state in your answer that this explanation is based on traditional commentary rather than direct canonical scripture."
        )

    allowed_an, allowed_can = get_allowlists_from_chunks(llm_chunks)

    # 3. LLM Generation
    system, user = build_rich_prompt(req.question, llm_chunks, req.book, allowed_an, allowed_can, extra_instr=extra_instructions)
    llm_client = get_llm_client()
    try:
        answer = llm_client([{"role": "system", "content": system}, {"role": "user", "content": user}])
    except Exception as e:
        dbg("H3", "rag.py", "LLM call failed", {"error": str(e)}); return chunks, f"LLM error: {e}"

    # 4. Citation Safety Check (Single Retry Loop)
    bad = get_illegal_citations(answer, allowed_an, allowed_can)
    if bad:
        extra = f"Your previous draft used citations that are NOT allowed: {', '.join(bad)}. Regenerate the answer using ONLY the ALLOWED CITATIONS list."
        system2, user2 = build_rich_prompt(req.question, llm_chunks, req.book, allowed_an, allowed_can, extra_instr=extra)
        try:
            answer = llm_client([{"role": "system", "content": system2}, {"role": "user", "content": user2}])
        except Exception: pass

    # 5. Deterministic Verification Gate & Pruning
    all_bad = get_illegal_citations(answer, allowed_an, allowed_can)
    if all_bad:
        # Programmatically strip disallowed citations
        for b in all_bad:
            pattern = r"\b" + re.escape(b) + r"\b"
            answer = re.sub(pattern, "", answer)
        # Remove empty or broken parentheses
        answer = re.sub(r"\(\s*\)", "", answer)
        answer = re.sub(r"\s+", " ", answer).strip()

    # Sanitization
    answer = re.sub(r"\b[Ee]xcerpt\s*\d+\b", "", answer)
    answer = re.sub(r"\n{3,}", "\n\n", answer).strip()

    # If the answer is safe-fallback or too empty after safety gates, return strict fallback
    if not answer or len(answer) < 15:
        answer = "The provided excerpts do not contain information to answer this question."

    return chunks, answer
