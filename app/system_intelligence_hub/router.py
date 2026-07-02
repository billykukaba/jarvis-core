"""FastAPI routes for the System Intelligence Hub.

Central coordination hub that connects all Jarvis intelligence systems, agents,
memory engines and autonomous modules.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.services.engine_registry import system_intelligence_hub
from app.system_intelligence_hub.schemas import (
    SystemIntelligenceHubEngineResponse,
    SystemIntelligenceHubRecord,
    SystemIntelligenceHubRecordResponse,
)
from app.system_intelligence_hub.system_intelligence_hub_engine import normalize_hub_id

# Router exposed to FastAPI as system_intelligence_hub_router in main.py.
system_intelligence_hub_router = APIRouter(tags=["System Intelligence Hub"])


def parse_path_hub_id(hub_id: str) -> str:
    """Decode URL path hub IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(hub_id.replace("+", " "))


@system_intelligence_hub_router.post(
    "/system_intelligence_hub/{user_id}",
    response_model=SystemIntelligenceHubRecordResponse,
    summary="Create system intelligence hub record",
    description=(
        "Create a new system intelligence hub record for the specified user. "
        "Central coordination hub that connects all Jarvis intelligence systems, "
        "agents, memory engines and autonomous modules."
    ),
)
async def create_system_intelligence_hub_record(
    user_id: str,
    request: SystemIntelligenceHubRecord,
) -> SystemIntelligenceHubRecordResponse:
    """Create and return a system intelligence hub record."""
    if system_intelligence_hub.hub_id_exists(user_id, request.hub_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="System intelligence hub record already exists",
        )

    record = system_intelligence_hub.create_record(user_id, request)
    return SystemIntelligenceHubRecordResponse.from_record(record)


@system_intelligence_hub_router.get(
    "/system_intelligence_hub/{user_id}",
    response_model=SystemIntelligenceHubEngineResponse,
    summary="Get all system intelligence hub records",
    description=(
        "Return all system intelligence hub records saved by the specified user. "
        "Central coordination hub that connects all Jarvis intelligence systems, "
        "agents, memory engines and autonomous modules."
    ),
)
async def get_system_intelligence_hub_records(
    user_id: str,
) -> SystemIntelligenceHubEngineResponse:
    """Return all system intelligence hub records for a user."""
    records = system_intelligence_hub.get_records(user_id)
    return SystemIntelligenceHubEngineResponse(
        user_id=user_id,
        system_intelligence_hub_records=[
            SystemIntelligenceHubRecordResponse.from_record(record)
            for record in records
        ],
    )


@system_intelligence_hub_router.get(
    "/system_intelligence_hub/{user_id}/{hub_id}",
    response_model=SystemIntelligenceHubRecordResponse,
    summary="Get one system intelligence hub record",
    description="Return one system intelligence hub record identified by hub ID.",
)
async def get_system_intelligence_hub_record(
    user_id: str,
    hub_id: str,
) -> SystemIntelligenceHubRecordResponse:
    """Return a single system intelligence hub record by ID."""
    decoded_id = parse_path_hub_id(hub_id)
    record = system_intelligence_hub.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="System intelligence hub record not found",
        )

    return SystemIntelligenceHubRecordResponse.from_record(record)


@system_intelligence_hub_router.put(
    "/system_intelligence_hub/{user_id}/{hub_id}",
    response_model=SystemIntelligenceHubRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update system intelligence hub record",
    description="Replace an existing system intelligence hub record with updated data.",
)
async def update_system_intelligence_hub_record(
    user_id: str,
    hub_id: str,
    request: SystemIntelligenceHubRecord,
) -> SystemIntelligenceHubRecordResponse:
    """Update and return a system intelligence hub record."""
    decoded_id = parse_path_hub_id(hub_id)

    if normalize_hub_id(request.hub_id) != normalize_hub_id(decoded_id):
        if system_intelligence_hub.hub_id_exists(user_id, request.hub_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="System intelligence hub record already exists",
            )

    record = system_intelligence_hub.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="System intelligence hub record not found",
        )

    return SystemIntelligenceHubRecordResponse.from_record(record)


@system_intelligence_hub_router.delete(
    "/system_intelligence_hub/{user_id}/{hub_id}",
    response_model=SystemIntelligenceHubRecordResponse,
    summary="Delete system intelligence hub record",
    description=(
        "Delete a system intelligence hub record and return the removed record."
    ),
)
async def delete_system_intelligence_hub_record(
    user_id: str,
    hub_id: str,
) -> SystemIntelligenceHubRecordResponse:
    """Delete a system intelligence hub record and return the deleted item."""
    decoded_id = parse_path_hub_id(hub_id)
    record = system_intelligence_hub.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="System intelligence hub record not found",
        )

    return SystemIntelligenceHubRecordResponse.from_record(record)
