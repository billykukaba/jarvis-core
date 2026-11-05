"""Shared OMNI engines. Local kernel first. No cloud provider is called."""

from app.engines.compat import catalog_counts, phase_a_matrix
from app.engines.connectors import attempt_connector, connector_gate
from app.engines.health import health_report
from app.engines.integration import serve
from app.engines.registry import list_engines, run_engine

__all__ = [
    "list_engines",
    "run_engine",
    "serve",
    "health_report",
    "attempt_connector",
    "connector_gate",
    "phase_a_matrix",
    "catalog_counts",
]
