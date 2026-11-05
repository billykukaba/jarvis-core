"""Capability ids for the foundation model adapter."""

from __future__ import annotations


def foundation_capability_specs() -> list[tuple[str, str, str]]:
    provider = "app.foundation_model"
    return [
        ("omni_foundation_olmo", "OLMo foundation language adapter", provider),
        ("omni_llm_gateway_local", "Local LLM gateway over foundation adapter", provider),
    ]
