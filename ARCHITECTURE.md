# damachat Architecture Blueprint

This document outlines the modular structure for transitioning damachat into a replicable language-learning and research ecosystem.

an1_app/
├── main.py                          # App + exception handlers
├── settings.py                      # Pydantic settings (flat, no config/ dir)
│
├── models.py                        # All schemas in one file (it's fine)
│
├── dependencies.py                  # FastAPI deps: get_user, get_retriever, get_llm
│
├── rag.py                           # ONE file: retrieve → process → generate
│   ├── def retrieve_chunks(...)
│   ├── def filter_chunks(...)  
│   ├── def build_prompt(...)
│   └── def generate_answer(...)
│
├── retrievers/                      # Plural - each is independent
│   ├── chroma.py                    # ChromaDB + embeddings
│   ├── vertex.py                    # Vertex bundle search
│   └── lexical.py                   # Fallback substring
│
├── llm_clients/                     # Plural - each is independent
│   ├── ollama.py
│   └── vertex.py
│
├── storage/
│   ├── conversations.py             # JSONL + index together (it's cohesive)
│   └── items.py                     # ItemDetail cache + loaders
│
├── auth/
│   ├── deps.py                      # get_current_user dependency
│   └── backends.py                  # Firebase + DIY implementations
│
├── routes/
│   ├── query.py                     # POST /api/query - calls rag.run()
│   ├── conversations.py
│   └── items.py
│
├── utils/
│   ├── strings.py                   # normalize, tokenize, preview
│   └── debug.py                     # _dbg functions
│
└── cli/
    └── build.py                     # Typer CLI for building indices
