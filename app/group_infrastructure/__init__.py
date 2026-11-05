"""Infrastructure super-agents. They call the resource, security, and recovery roles already in OMNI."""

from app.group_infrastructure.registry import list_agents, list_super_agents, run_agent

__all__ = ["list_agents", "list_super_agents", "run_agent"]
