"""OMNI Recherche. Ten specialties read the sources the caller already supplied.

The web connector stays closed. Nothing here fetches a page, invents a fact,
or presents an undated note as current news.
"""

from app.group_search.registry import investigate, list_agents, list_super_agents, run_agent

__all__ = ["investigate", "list_agents", "list_super_agents", "run_agent"]
