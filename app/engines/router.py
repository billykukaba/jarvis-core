"""HTTP surface for the shared engine registry and connector gate."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.engines import audit_log
from app.engines.access import access_status, enforce_api_token
from app.engines.compat import catalog_counts, phase_a_matrix
from app.engines.connectors import attempt_connector
from app.engines.health import health_report
from app.engines.registry import list_engines, run_engine
from app.engines.secrets import secrets_status
from app.privacy.policy import security_snapshot

engines_router = APIRouter(tags=["OMNI Engines A8"], dependencies=[Depends(enforce_api_token)])


class EngineRunRequest(BaseModel):
    engine_id: str
    payload: dict[str, Any] = Field(default_factory=dict)


class ConnectorRequest(BaseModel):
    action: str
    connector_id: str = "funet"
    grants: list[str] = Field(default_factory=list)
    confirm: bool = False
    timeout_ms: int = 3000
    send_private: bool = False


@engines_router.get("/engines", summary="List logical OMNI engines")
async def engines_list() -> dict[str, Any]:
    rows = list_engines()
    return {
        "count": len(rows),
        "engines": rows,
        "azure_used": False,
        "external_execution": False,
    }


@engines_router.get("/engines/health", summary="Health of logical engines and adapters")
async def engines_health(light: bool = True) -> dict[str, Any]:
    return health_report(light=light)


@engines_router.get("/engines/secrets/status", summary="Secret presence without values")
async def engines_secrets() -> dict[str, Any]:
    return secrets_status()


@engines_router.get("/engines/access/status", summary="Optional API token gate status")
async def engines_access() -> dict[str, Any]:
    return access_status()


@engines_router.get("/engines/security", summary="A9 security snapshot")
async def engines_security() -> dict[str, Any]:
    return security_snapshot()


@engines_router.get("/engines/compat", summary="Phase A import compatibility matrix")
async def engines_compat() -> dict[str, Any]:
    return {
        "matrix": phase_a_matrix(),
        "catalog": catalog_counts(),
    }


@engines_router.get("/engines/audit", summary="Recent redacted technical journal")
async def engines_audit(limit: int = 20) -> dict[str, Any]:
    return {"entries": audit_log.recent(limit), "values_exposed": False}


@engines_router.post("/engines/run", summary="Run one logical engine locally")
async def engines_run(request: EngineRunRequest) -> dict[str, Any]:
    safe_payload = audit_log.redact_mapping(request.payload)
    result = run_engine(request.engine_id, safe_payload)
    audit_log.record(
        "engine_run",
        detail={"engine_id": request.engine_id, "status": result.get("status"), "azure_used": False},
    )
    return result


@engines_router.post("/engines/connectors/attempt", summary="Attempt a gated connector prepare")
async def engines_connector(request: ConnectorRequest) -> dict[str, Any]:
    return attempt_connector(
        request.action,
        connector_id=request.connector_id,
        grants=request.grants,
        confirm=request.confirm,
        timeout_ms=request.timeout_ms,
        private_payload={"send_private": request.send_private},
    )
