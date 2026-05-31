import asyncio
import sys
import time
from pathlib import Path

# Setup path to include 'lang'
ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "lang"))

from an1_app.models import QueryRequest
from an1_app.rag import run_rag
from sentence_transformers import SentenceTransformer

QUESTIONS = [
    ("AN 20.1.95", "What did the Buddha tell the ascetic Vappa about the waning of ignorance and the flow of asavas?"),
    ("AN 4.20.194", "What is the 'men of the leopard's path' and how does it relate to the purification of moral conduct?"),
    ("AN 5.20.1210", "What are the five specific disadvantages for a monk who falls asleep without mindfulness?"),
    ("AN 5.22.211", "What five consequences should a monk expect if they abuse or revile an Aryan?"),
    ("AN 5.22.213", "How does failing in morals lead to a loss of wealth, according to this sutta?"),
    ("AN 5.23.223", "Why is staying too long in one place considered a disadvantage for a monk's practice?"),
    ("AN 5.23.226", "What are the dangers of a monk spending too much time in the company of families?"),
    ("AN 5.24.234", "How can a resident monk be of great service to their fellow residents?"),
    ("AN 5.24.235", "In what five ways can a monk show true compassion (pity) towards householders?"),
    ("AN 5.25.250", "What are the dangers of becoming too personally devoted to a single monk?"),
    ("AN 5.26.254", "What are the five forms of stinginess, and which one does the Buddha call the meanest?"),
    ("AN 7.7.65", "What is the metaphor of the celestial coral tree (Kovilara) and the rejoicing of the devas?"),
    ("AN 7.7.66", "What was Sariputta's reflection on who a monk should respect and rely upon?"),
    ("AN 7.7.67", "Why does a monk's wish to be free from asavas often fail if they don't apply themselves to practice?")
]

async def main():
    print(f"Starting Knowledge Audit for 14 Suttas...")
    model = SentenceTransformer("all-MiniLM-L6-v2")

    report_path = Path("DAMA_LANCE_REPORT.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# Dama Knowledge Audit: LanceDB (Pipeline Data)\n")
        f.write(f"Generated on: {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write("This report evaluates the RAG performance of pipeline-generated suttas using the 'Gold Standard' logic.\n\n")

    for i, (sid, q) in enumerate(QUESTIONS):
        print(f"[{i+1}/14] Querying {sid}...")
        start = time.time()

        req = QueryRequest(question=q, use_llm=True, book="all")
        try:
            chunks, answer = await run_rag(req, embed_model=model)
            latency = time.time() - start

            with open(report_path, "a", encoding="utf-8") as f:
                f.write(f"## {i+1}. {sid}\n")
                f.write(f"**Question:** {q}\n\n")
                f.write(f"**Sources Found:** {', '.join(set(c.suttaid for c in chunks))}\n\n")
                f.write(f"**AI Answer:**\n{answer}\n\n")
                f.write(f"--- (Latency: {latency:.2f}s) ---\n\n")
        except Exception as e:
            print(f"Error on {sid}: {e}")
            with open(report_path, "a", encoding="utf-8") as f:
                f.write(f"## {i+1}. {sid}\n**Error:** {str(e)}\n\n")

    print(f"\nAudit Complete! Report saved to: {report_path.absolute()}")

if __name__ == "__main__":
    asyncio.run(main())
