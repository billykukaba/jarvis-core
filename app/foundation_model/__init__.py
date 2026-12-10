"""A10 foundation model package — OLMo collaborates under OMNI control."""

from app.foundation_model.adapter import OlmoAdapter, get_adapter, reset_adapter
from app.foundation_model.collaboration import assist_collaborative, collaborate
from app.foundation_model.controlled_context import build_controlled_context
from app.foundation_model.cycle_bridge import assist_with_foundation
from app.foundation_model.hardware import load_decision, probe_hardware, runtime_prepare_decision
from app.foundation_model.inventory import official_inventory
from app.foundation_model.runtime import runtime_status
from app.foundation_model.tool_catalog import catalog_for_model
from app.foundation_model.tool_parse import parse_and_stage, parse_tool_proposal

__all__ = [
    "OlmoAdapter",
    "assist_collaborative",
    "assist_with_foundation",
    "build_controlled_context",
    "catalog_for_model",
    "collaborate",
    "get_adapter",
    "load_decision",
    "official_inventory",
    "parse_and_stage",
    "parse_tool_proposal",
    "probe_hardware",
    "reset_adapter",
    "runtime_prepare_decision",
    "runtime_status",
]
