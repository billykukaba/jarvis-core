"""Situational Awareness — Étape 31.

Continuous situational awareness & real-time context.
Composes ContextEngine + World Model + Mission + Predictive.
NOT a second Event Bus / Memory / World Model / Notification engine.
Context when needed — not surveillance by default.
"""

from app.situational_awareness.engine import SituationalAwarenessEngine

__all__ = ["SituationalAwarenessEngine"]
