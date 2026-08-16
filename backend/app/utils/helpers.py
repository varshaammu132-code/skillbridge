"""
General-purpose helpers: MongoDB ObjectId validation and document serialization.
"""
from typing import Any, Dict, Optional

from bson import ObjectId
from bson.errors import InvalidId


def is_valid_object_id(value: str) -> bool:
    """Return True if value is a syntactically valid MongoDB ObjectId."""
    if not value or not isinstance(value, str):
        return False
    try:
        ObjectId(value)
        return True
    except (InvalidId, TypeError):
        return False


def to_object_id(value: str) -> ObjectId:
    return ObjectId(value)


def serialize_doc(doc: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """
    Convert a MongoDB document into a JSON-serializable dict.

    - Renames `_id` to `id` and converts it to a string.
    - Recursively converts any ObjectId values to strings.
    """
    if doc is None:
        return None
    res = {}
    for k, v in doc.items():
        if k == "_id":
            res["id"] = str(v)
        elif isinstance(v, ObjectId):
            res[k] = str(v)
        elif isinstance(v, dict):
            res[k] = serialize_doc(v)
        elif isinstance(v, list):
            res[k] = [
                serialize_doc(item) if isinstance(item, dict) else (str(item) if isinstance(item, ObjectId) else item)
                for item in v
            ]
        else:
            res[k] = v
    return res
