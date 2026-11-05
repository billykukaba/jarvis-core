"""Four speed super-agents. With the six anti-latency super-agents they make ten.

They read timings and plans the caller already supplied. They do not claim
that a live answer became faster, and they do not start a parallel run.
"""

from app.group_speed.registry import list_agents, list_super_agents, run_agent

__all__ = ["list_agents", "list_super_agents", "run_agent"]
