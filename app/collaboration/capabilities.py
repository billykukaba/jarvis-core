"""Capability ids for the existing cognitive registry."""

from __future__ import annotations


def collaboration_capability_specs() -> list[tuple[str, str, str]]:
    provider = "app.collaboration"
    return [
        ("omni_autonomy_collab", "Autonomous mission bridge with human control", provider),
        ("omni_task_tracking", "Task and mission status through sovereign runtime", provider),
        ("omni_agent_delegation", "Delegation via existing AgentOrchestrator", provider),
    ]
