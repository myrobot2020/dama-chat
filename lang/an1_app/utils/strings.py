import re
from typing import Any, List

def normalize_suttaid_an1(raw: Any) -> str:
    """Canonical form: 'AN 1.5.8'"""
    s = str(raw or "").strip()
    if not s:
        return ""
    s = re.sub(r"^AN\s*", "AN ", s, flags=re.I).strip()
    if s.upper().startswith("AN ") and len(s) > 3:
        return "AN " + s[3:].strip()
    if re.match(r"^\d", s):
        return "AN " + s
    return s

def normalize_suttaid_an2(raw: Any) -> str:
    """Canonical form: 'AN 2.1.2'"""
    s = str(raw or "").strip()
    if not s:
        return ""
    if re.match(r"^AN\s+", s, flags=re.I):
        tail = re.sub(r"^AN\s+", "", s, flags=re.I).strip()
        return ("AN " + tail) if tail else ""
    return "AN " + s

def normalize_commentary_id(raw: Any) -> str:
    """Canonical form: 'cAN 1.5.8'"""
    s = str(raw or "").strip()
    if not s:
        return ""
    s = re.sub(r"^c\s*an\s*", "cAN ", s, flags=re.I).strip()
    if s.lower().startswith("can") and not s.startswith("cAN "):
        s = "cAN " + s[3:].strip()
    return s

def preview_text(text: str, limit: int = 1600) -> str:
    s = (text or "").strip()
    if not s:
        return ""
    if len(s) <= limit:
        return s
    return s[:limit].rstrip() + "…"

def tokenize_query(q: str, stopwords: set) -> List[str]:
    tokens = [
        t for t in re.findall(r"[a-zA-Z0-9']+", (q or "").lower())
        if len(t) >= 3 and t not in stopwords
    ]
    return tokens[:12]
