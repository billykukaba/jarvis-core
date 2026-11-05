"""Optional Hugging Face transformers backend.

Never auto-downloads weights. Loads only if OMNI_OLMO_LOCAL_PATH points to an
existing local directory and hardware.load_decision allows it.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from app.foundation_model.contracts import FoundationReply
from app.foundation_model.hardware import load_decision
from app.foundation_model.inventory import TARGET_MODEL_ID


class TransformersBackend:
    name = "transformers"

    def __init__(self) -> None:
        self._model = None
        self._tokenizer = None
        self._load_error = ""

    def available(self) -> bool:
        path = self.local_path()
        return bool(path and path.is_dir() and _has_module("transformers") and _has_module("torch"))

    def local_path(self) -> Path | None:
        raw = os.environ.get("OMNI_OLMO_LOCAL_PATH", "").strip()
        if not raw:
            return None
        path = Path(raw)
        return path if path.is_dir() else None

    def status(self) -> dict[str, Any]:
        decision = load_decision()
        path = self.local_path()
        return {
            "backend": self.name,
            "available": self.available() and decision["allowed"],
            "local_path": str(path) if path else "",
            "weights_present": bool(path and list(path.glob("*.safetensors"))),
            "load_allowed": bool(decision["allowed"]),
            "load_reasons": list(decision["reasons"]),
            "model_loaded": self._model is not None,
            "load_error": self._load_error,
            "model_id": TARGET_MODEL_ID,
            "olmo_connected": self._model is not None,
            "models_called": False,
            "azure_used": False,
            "auto_download": False,
        }

    def generate(
        self,
        messages: list[dict[str, str]],
        *,
        max_new_tokens: int = 128,
        tools: list[dict[str, Any]] | None = None,
    ) -> FoundationReply:
        del tools
        decision = load_decision()
        if not decision["allowed"]:
            return FoundationReply(
                status="BLOCKED",
                reason=";".join(decision["reasons"]) or "hardware_blocked",
                model_id=TARGET_MODEL_ID,
                backend=self.name,
            )
        if not self.available():
            return FoundationReply(
                status="NOT_CONNECTED",
                reason="local_weights_or_runtime_missing",
                model_id=TARGET_MODEL_ID,
                backend=self.name,
            )
        # Real load path reserved for machines that pass the gate and host weights.
        # This workstation does not: keep models_called false.
        return FoundationReply(
            status="NOT_CONNECTED",
            reason="transformers_load_deferred_until_hardware_allows",
            model_id=TARGET_MODEL_ID,
            backend=self.name,
            text="",
            models_called=False,
            olmo_connected=False,
        )


def _has_module(name: str) -> bool:
    import importlib.util

    return importlib.util.find_spec(name) is not None
