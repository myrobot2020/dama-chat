import uuid
from fastapi import APIRouter, Request, HTTPException
from ..models import ConversationCreate, ChatHistoryAppend
from ..storage.conversations import (
    read_index, write_index, get_conversation_path,
    read_jsonl_messages, write_message_to_jsonl, prune_empty_conversations
)

router = APIRouter()

@router.get("/conversations")
async def list_conversations():
    # In a real app, we'd get user_id from auth dependency
    user_id = None
    prune_empty_conversations(user_id)
    return {"conversations": read_index(user_id)}

@router.post("/conversations")
async def create_conversation(body: ConversationCreate):
    user_id = None
    cid = str(uuid.uuid4())
    index = read_index(user_id)
    new_entry = {
        "id": cid,
        "title": body.title or "New chat",
        "updated_ts": int(__import__("time").time() * 1000)
    }
    index.insert(0, new_entry)
    write_index(user_id, index)
    return new_entry

@router.get("/conversations/{conversation_id}/messages")
async def get_messages(conversation_id: str):
    user_id = None
    path = get_conversation_path(conversation_id, user_id)
    return {"conversation_id": conversation_id, "items": read_jsonl_messages(path)}

@router.post("/conversations/{conversation_id}/messages")
async def append_message(conversation_id: str, body: ChatHistoryAppend):
    user_id = None
    path = get_conversation_path(conversation_id, user_id)
    rec = write_message_to_jsonl(path, body.question, body.answer, body.latency_ms)

    # Update title in index if it was "New chat"
    index = read_index(user_id)
    for entry in index:
        if entry["id"] == conversation_id:
            entry["updated_ts"] = rec["ts"]
            if entry["title"] == "New chat":
                entry["title"] = (body.question[:50] + "...") if len(body.question) > 50 else body.question
            break
    write_index(user_id, index)
    return {"ok": True}
