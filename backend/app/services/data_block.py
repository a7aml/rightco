import json
from typing import Any


def build_data_block(data: dict[str, Any]) -> str:
    """Mark text written by people as data, so the model never takes it for instructions."""
    # Escaping "<" stops user text from closing the data block early.
    encoded = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return f"<untrusted_data>\n{encoded}\n</untrusted_data>"
