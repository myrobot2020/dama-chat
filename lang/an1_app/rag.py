from typing import List, Set, Tuple
from .models import Chunk, QueryRequest
from .retrievers.chroma import retrieve_chroma
from .retrievers.lexical import retrieve_lexical
from .llm_clients.ollama import ollama_chat
from .utils.strings import preview_text
from .utils.debug import dbg

def filter_chunks(chunks: List[Chunk]) -> List[Chunk]:
    """Remove empty commentary or CHAIN chunks for the LLM."""
    out = []
    for c in chunks:
        if (c.kind or "").lower() == "chain": continue
        # Add more specific filtering if needed
        out.append(c)
    return out

def build_prompt(query: str, chunks: List[Chunk]) -> Tuple[str, str]:
    """Construct system and user messages."""
    # Simplified version of the massive prompt in an1_app.py
    numbered = ""
    for i, c in enumerate(chunks):
        numbered += f"[{i+1} | suttaid: {c.suttaid} | kind: {c.kind}]\n{c.text}\n\n"

    system = (
        "You are a friendly assistant answering from the Anguttara Nikāya suttas and commentary.\n"
        "Cite with (AN ...) for suttas and (cAN ...) for commentary based on the headers.\n"
        "Keep answers concise and paraphrase clearly."
    )
    user = f"Question: {query}\n\nPASSAGES:\n{numbered}\n\nAnswer concisely with citations."
    return system, user

def generate_answer(query: str, chunks: List[Chunk]) -> str:
    if not chunks:
        return "The provided excerpts do not contain information to answer this question."

    system, user = build_prompt(query, chunks)
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user}
    ]

    # For now, default to Ollama
    return ollama_chat(messages)

def run_rag(req: QueryRequest, embed_model: Any = None) -> Tuple[List[Chunk], str]:
    """The main entry point for the RAG flow."""
    # 1. Retrieve
    chunks = []
    try:
        if embed_model and req.book != "all":
             chunks = retrieve_chroma(embed_model, req.question, req.k, req.book)
        else:
             # Merged retrieval or lexical fallback
             chunks = retrieve_lexical(req.question, req.k, req.book)
    except Exception as e:
        dbg("H2", "rag.py:run_rag", "Retrieval failed", {"error": str(e)})
        chunks = retrieve_lexical(req.question, req.k, req.book)

    # 2. Filter
    llm_chunks = filter_chunks(chunks[:10])

    # 3. Generate
    answer = ""
    if req.use_llm:
        try:
            answer = generate_answer(req.question, llm_chunks)
        except Exception as e:
            answer = f"Error generating answer: {e}"

    return chunks, answer
