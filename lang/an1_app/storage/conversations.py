import json
import os
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional
from ..settings import settings

def get_user_storage_dir(user_id: Optional[int]) -> Path:
    if user_id is None:
        path = settings.CONVERSATIONS_DIR
    else:
        path = settings.CONVERSATIONS_DIR / "users" / str(user_id)
    path.mkdir(parents=True, exist_ok=True)
    return path

def get_conversation_path(conversation_id: str, user_id: Optional[int]) -> Path:
    cid = str(conversation_id).strip().lower()
    base = get_user_storage_dir(user_id)
    return (base / f"{cid}.jsonl").resolve()

def read_jsonl_messages(path: Path) -> List[Dict[str, Any]]:
    messages = []
    if not path.is_file():
        return messages
    try:
        with path.open("r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line: continue
                try:
                    messages.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except Exception:
        pass
    return messages

def write_message_to_jsonl(path: Path, q: str, a: str, latency_ms: int):
    rec = {
        "ts": int(time.time() * 1000),
        "q": q,
        "a": a,
        "latency_ms": latency_ms
    }
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec

def read_index(user_id: Optional[int]) -> List[Dict[str, Any]]:
    path = get_user_storage_dir(user_id) / "conversations_index.json"
    if not path.is_file():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []

def write_index(user_id: Optional[int], index: List[Dict[str, Any]]):
    path = get_user_storage_dir(user_id) / "conversations_index.json"
    path.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
