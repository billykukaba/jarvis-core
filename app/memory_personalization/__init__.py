"""Memory & Personalization Engine — JARVIS Core Étape 2 (Memory).

Owns short-term, long-term, and situational context memory per user.
Host apps (FUNET) never store intelligent memory locally.
"""

from __future__ import annotations

from app.memory_personalization.engine import MemoryPersonalizationEngine

__all__ = ["MemoryPersonalizationEngine"]
