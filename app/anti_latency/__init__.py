"""Anti-latency super-intelligences. They advise on existing paths.

They are not registered in the kernel and they do not start a second brain.
"""

from app.anti_latency.registry import advise, list_agents, list_super_agents, run_agent

__all__ = ["advise", "list_agents", "list_super_agents", "run_agent"]
