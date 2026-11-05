"""Communication super-agents. They call the chat, live, spatial, and meeting roles already in OMNI."""

from app.group_communication.registry import list_agents, list_super_agents, run_agent

__all__ = ["list_agents", "list_super_agents", "run_agent"]
