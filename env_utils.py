import json
import os
from typing import Any, Dict, Optional


def get_first_env(*names: str) -> str:
    """Return the first non-empty environment variable value from a list of names."""
    for name in names:
        if not name:
            continue
        value = os.getenv(name)
        if value is None:
            continue
        value = str(value).strip()
        if value:
            return value
    return ""


def get_json_env(*names: str) -> Optional[Dict[str, Any]]:
    """
    Parse a JSON object stored in an environment variable.

    Accepts either a raw JSON string or a JSON string wrapped in single/double quotes.
    Returns None if not present or not valid JSON.
    """
    raw = get_first_env(*names)
    if not raw:
        return None

    candidate = raw.strip()
    if len(candidate) >= 2 and candidate[0] == candidate[-1] and candidate[0] in ("'", '"'):
        candidate = candidate[1:-1].strip()

    try:
        data = json.loads(candidate)
    except json.JSONDecodeError:
        return None

    return data if isinstance(data, dict) else None

