"""Secret presence checks. Values never leave this module."""

from __future__ import annotations

import os
from typing import Any

# Names that may exist in the environment. Values are never returned.
_WATCHED = (
    "OMNI_API_TOKEN",
    "OMNI_AZURE_SPEECH_KEY",
    "OMNI_AZURE_OPENAI_KEY",
    "AZURE_SPEECH_KEY",
    "OPENAI_API_KEY",
)


def secret_names() -> list[str]:
    return list(_WATCHED)


def secret_present(name: str) -> bool:
    key = (name or "").strip()
    if not key:
        return False
    value = os.environ.get(key)
    return bool(value and str(value).strip())


def secrets_status() -> dict[str, Any]:
    present = {name: secret_present(name) for name in _WATCHED}
    return {
        "names": list(_WATCHED),
        "present": present,
        "values_exposed": False,
        "stored_in_source": False,
        "azure_used": False,
    }


def assert_no_plaintext_secret(text: str) -> bool:
    """Return True when the sample does not look like a hardcoded cloud key assignment."""
    lowered = (text or "").lower()
    banned = (
        'azure_speech_key = "',
        "azure_speech_key = '",
        'openai_api_key = "',
        "openai_api_key = '",
        'api_key = "sk-',
        "api_key = 'sk-",
    )
    return not any(token in lowered for token in banned)
