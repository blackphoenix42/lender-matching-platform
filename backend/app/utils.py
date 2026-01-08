from typing import Any, Dict

def get_fact(obj: Dict[str, Any], path: str) -> Any:
    cur: Any = obj
    for part in path.split("."):
        if cur is None:
            return None
        if isinstance(cur, dict):
            cur = cur.get(part)
        else:
            return None
    return cur

def safe_int(x):
    try:
        return int(x)
    except Exception:
        return None
