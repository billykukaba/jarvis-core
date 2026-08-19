"""Public Resource Optimization API — /v1/jarvis/optimize/* (Étape 25)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import resource_optimization_engine

router = APIRouter(prefix="/v1/jarvis/optimize", tags=["jarvis-optimize-v1"])


class OptimizeRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    task: str = ""
    capability: str = "intent"
    profile: str = "BALANCED"
    quality: str = "Normal"
    privacyLocal: bool = False
    sensitive: bool = False
    interactive: bool = True
    key: str | None = None
    value: Any = None
    ttlSec: float | None = None
    requestKey: str | None = None
    idempotent: bool = True
    store: bool = False
    result: Any = None
    priority: str = "secondary"
    pressure: bool = False
    threshold: str = "normal"
    azureEnabled: bool | None = None
    localDisabled: bool | None = None
    service: str | None = None
    units: int = 1
    daily: float | None = None
    monthly: float | None = None
    callLimits: dict[str, int] = Field(default_factory=dict)
    failedProvider: str | None = None
    providerId: str | None = None
    latencyMs: int | None = None


class OptimizeResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> OptimizeResponse:
    return OptimizeResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


@router.post("/status", response_model=OptimizeResponse)
async def opt_status(request: OptimizeRequest) -> OptimizeResponse:
    return _resp(resource_optimization_engine.status(user_id=request.userId))


@router.post("/report", response_model=OptimizeResponse)
async def opt_report(request: OptimizeRequest) -> OptimizeResponse:
    return _resp(resource_optimization_engine.report(user_id=request.userId))


@router.post("/profile", response_model=OptimizeResponse)
async def opt_profile(request: OptimizeRequest) -> OptimizeResponse:
    return _resp(
        resource_optimization_engine.set_profile(
            user_id=request.userId, profile=request.profile
        )
    )


@router.post("/budget", response_model=OptimizeResponse)
async def opt_budget(request: OptimizeRequest) -> OptimizeResponse:
    return _resp(
        resource_optimization_engine.set_budget(
            user_id=request.userId,
            daily=request.daily,
            monthly=request.monthly,
            call_limits=request.callLimits or None,
        )
    )


@router.post("/threshold", response_model=OptimizeResponse)
async def opt_threshold(request: OptimizeRequest) -> OptimizeResponse:
    return _resp(
        resource_optimization_engine.set_threshold(
            user_id=request.userId, threshold=request.threshold
        )
    )


@router.post("/classify", response_model=OptimizeResponse)
async def opt_classify(request: OptimizeRequest) -> OptimizeResponse:
    return _resp(
        resource_optimization_engine.classify(
            user_id=request.userId, text=request.text, task=request.task
        )
    )


@router.post("/route", response_model=OptimizeResponse)
async def opt_route(request: OptimizeRequest) -> OptimizeResponse:
    return _resp(
        resource_optimization_engine.route(
            user_id=request.userId,
            capability=request.capability,
            text=request.text,
            quality=request.quality,
            privacy_local=request.privacyLocal,
            sensitive=request.sensitive,
            interactive=request.interactive,
        )
    )


@router.post("/escalate", response_model=OptimizeResponse)
async def opt_escalate(request: OptimizeRequest) -> OptimizeResponse:
    return _resp(
        resource_optimization_engine.escalate(
            user_id=request.userId,
            capability=request.capability,
            failed_provider=request.failedProvider,
            privacy_local=request.privacyLocal,
        )
    )


@router.post("/cache/get", response_model=OptimizeResponse)
async def opt_cache_get(request: OptimizeRequest) -> OptimizeResponse:
    return _resp(
        resource_optimization_engine.cache_get(
            user_id=request.userId,
            key=str(request.key or ""),
            sensitive=request.sensitive,
        )
    )


@router.post("/cache/put", response_model=OptimizeResponse)
async def opt_cache_put(request: OptimizeRequest) -> OptimizeResponse:
    return _resp(
        resource_optimization_engine.cache_put(
            user_id=request.userId,
            key=str(request.key or ""),
            value=request.value,
            ttl_s=request.ttlSec,
            sensitive=request.sensitive,
        )
    )


@router.post("/cache/invalidate", response_model=OptimizeResponse)
async def opt_cache_inv(request: OptimizeRequest) -> OptimizeResponse:
    return _resp(
        resource_optimization_engine.cache_invalidate(
            user_id=request.userId, key=request.key
        )
    )


@router.post("/dedupe", response_model=OptimizeResponse)
async def opt_dedupe(request: OptimizeRequest) -> OptimizeResponse:
    return _resp(
        resource_optimization_engine.dedupe(
            user_id=request.userId,
            request_key=str(request.requestKey or request.key or ""),
            idempotent=request.idempotent,
            result=request.result,
            store=request.store,
        )
    )


@router.post("/background", response_model=OptimizeResponse)
async def opt_background(request: OptimizeRequest) -> OptimizeResponse:
    return _resp(
        resource_optimization_engine.schedule_background(
            user_id=request.userId,
            task=str(request.task or request.text or "bg"),
            priority=request.priority,
        )
    )


@router.post("/pressure", response_model=OptimizeResponse)
async def opt_pressure(request: OptimizeRequest) -> OptimizeResponse:
    return _resp(
        resource_optimization_engine.set_pressure(
            user_id=request.userId, pressure=request.pressure
        )
    )


@router.post("/azure", response_model=OptimizeResponse)
async def opt_azure(request: OptimizeRequest) -> OptimizeResponse:
    if request.azureEnabled is not None:
        return _resp(
            resource_optimization_engine.set_azure_enabled(
                enabled=bool(request.azureEnabled)
            )
        )
    if request.service:
        return _resp(
            resource_optimization_engine.record_azure_call(
                service=str(request.service), units=request.units
            )
        )
    return _resp(resource_optimization_engine.status(user_id=request.userId))


@router.post("/local", response_model=OptimizeResponse)
async def opt_local(request: OptimizeRequest) -> OptimizeResponse:
    return _resp(
        resource_optimization_engine.disable_local(
            capability=request.capability,
            disabled=bool(
                request.localDisabled if request.localDisabled is not None else True
            ),
        )
    )


@router.post("/latency", response_model=OptimizeResponse)
async def opt_latency(request: OptimizeRequest) -> OptimizeResponse:
    return _resp(
        resource_optimization_engine.set_provider_latency(
            capability=request.capability,
            provider_id=str(request.providerId or ""),
            latency_ms=int(request.latencyMs or 0),
        )
    )


@router.post("/assist", response_model=OptimizeResponse)
async def opt_assist(request: OptimizeRequest) -> OptimizeResponse:
    return _resp(
        resource_optimization_engine.assist(
            user_id=request.userId, text=request.text
        )
    )
