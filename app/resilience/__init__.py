"""Resilience, Failover & Continuity — Étape 24.

Composes System Health (Étape 23). No second monitoring/recovery brain.
Never bypasses Trust & Safety or permissions during failover.
"""

from __future__ import annotations

from app.resilience.engine import ResilienceEngine

__all__ = ["ResilienceEngine"]
