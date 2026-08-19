"""Vector store abstraction (Étape 22) — Qdrant-compatible interface.

Default: in-memory index. No second vector DB if one exists later — swap provider.
"""

from __future__ import annotations

import math
import time
import uuid
from abc import ABC, abstractmethod
from typing import Any


class VectorStore(ABC):
    name: str = "abstract"

    @abstractmethod
    def upsert(
        self,
        *,
        collection: str,
        text: str,
        vector: list[float],
        metadata: dict[str, Any] | None = None,
        doc_id: str | None = None,
    ) -> str:
        raise NotImplementedError

    @abstractmethod
    def search(
        self,
        *,
        collection: str,
        vector: list[float],
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def clear(self, collection: str) -> None:
        raise NotImplementedError

    def info(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "qdrantCompatible": True,
            "paidLLM": False,
        }


def _cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(x * x for x in b)) or 1.0
    return dot / (na * nb)


class InMemoryVectorStore(VectorStore):
    """Local vector index — Qdrant-shaped API for future swap."""

    name = "in_memory"

    def __init__(self) -> None:
        self._cols: dict[str, dict[str, dict[str, Any]]] = {}

    def upsert(
        self,
        *,
        collection: str,
        text: str,
        vector: list[float],
        metadata: dict[str, Any] | None = None,
        doc_id: str | None = None,
    ) -> str:
        col = self._cols.setdefault(collection, {})
        did = doc_id or f"v_{uuid.uuid4().hex[:10]}"
        col[did] = {
            "id": did,
            "text": text,
            "vector": list(vector),
            "metadata": dict(metadata or {}),
            "updatedAt": time.time(),
        }
        return did

    def search(
        self,
        *,
        collection: str,
        vector: list[float],
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        col = self._cols.get(collection) or {}
        scored = []
        for doc in col.values():
            score = _cosine(vector, doc["vector"])
            scored.append(
                {
                    "id": doc["id"],
                    "text": doc["text"],
                    "score": round(score, 4),
                    "metadata": doc["metadata"],
                }
            )
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[: max(1, limit)]

    def clear(self, collection: str) -> None:
        self._cols.pop(collection, None)

    def info(self) -> dict[str, Any]:
        data = super().info()
        data["collections"] = {
            k: len(v) for k, v in self._cols.items()
        }
        data["license"] = "project-local"
        return data
