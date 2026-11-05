"""Fifty named responsibilities. Five super-agents, ten specialists each.

Each specialist calls a job that already exists. None of them opens a model,
fetches the web, speaks audio, or publishes a FUNET action.
"""

from app.group_propositions.registry import list_agents, list_super_agents, run_agent

__all__ = ["list_agents", "list_super_agents", "run_agent"]
