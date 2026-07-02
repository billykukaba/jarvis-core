"""FastAPI routes for the Jarvis Unified Agent Network.

Unifies Jarvis voice agents, vision agents, memory agents, internet agents,
research agents and autonomous agents into one collaborative agent network.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.jarvis_unified_agent_network.jarvis_unified_agent_network_engine import (
    normalize_network_id,
)
from app.jarvis_unified_agent_network.schemas import (
    JarvisUnifiedAgentNetworkEngineResponse,
    JarvisUnifiedAgentNetworkRecord,
    JarvisUnifiedAgentNetworkRecordResponse,
)
from app.services.engine_registry import jarvis_unified_agent_network

# Router exposed to FastAPI as jarvis_unified_agent_network_router in main.py.
jarvis_unified_agent_network_router = APIRouter(tags=["Jarvis Unified Agent Network"])


def parse_path_network_id(network_id: str) -> str:
    """Decode URL path network IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(network_id.replace("+", " "))


@jarvis_unified_agent_network_router.post(
    "/jarvis_unified_agent_network/{user_id}",
    response_model=JarvisUnifiedAgentNetworkRecordResponse,
    summary="Create unified agent network record",
    description=(
        "Create a new unified agent network record for the specified user. "
        "Unifies Jarvis voice agents, vision agents, memory agents, internet "
        "agents, research agents and autonomous agents into one collaborative "
        "agent network."
    ),
)
async def create_jarvis_unified_agent_network_record(
    user_id: str,
    request: JarvisUnifiedAgentNetworkRecord,
) -> JarvisUnifiedAgentNetworkRecordResponse:
    """Create and return a unified agent network record."""
    if jarvis_unified_agent_network.network_id_exists(user_id, request.network_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unified agent network record already exists",
        )

    record = jarvis_unified_agent_network.create_record(user_id, request)
    return JarvisUnifiedAgentNetworkRecordResponse.from_record(record)


@jarvis_unified_agent_network_router.get(
    "/jarvis_unified_agent_network/{user_id}",
    response_model=JarvisUnifiedAgentNetworkEngineResponse,
    summary="Get all unified agent network records",
    description=(
        "Return all unified agent network records saved by the specified user. "
        "Unifies Jarvis voice agents, vision agents, memory agents, internet "
        "agents, research agents and autonomous agents into one collaborative "
        "agent network."
    ),
)
async def get_jarvis_unified_agent_network_records(
    user_id: str,
) -> JarvisUnifiedAgentNetworkEngineResponse:
    """Return all unified agent network records for a user."""
    records = jarvis_unified_agent_network.get_records(user_id)
    return JarvisUnifiedAgentNetworkEngineResponse(
        user_id=user_id,
        jarvis_unified_agent_network_records=[
            JarvisUnifiedAgentNetworkRecordResponse.from_record(record)
            for record in records
        ],
    )


@jarvis_unified_agent_network_router.get(
    "/jarvis_unified_agent_network/{user_id}/{network_id}",
    response_model=JarvisUnifiedAgentNetworkRecordResponse,
    summary="Get one unified agent network record",
    description="Return one unified agent network record identified by network ID.",
)
async def get_jarvis_unified_agent_network_record(
    user_id: str,
    network_id: str,
) -> JarvisUnifiedAgentNetworkRecordResponse:
    """Return a single unified agent network record by ID."""
    decoded_id = parse_path_network_id(network_id)
    record = jarvis_unified_agent_network.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified agent network record not found",
        )

    return JarvisUnifiedAgentNetworkRecordResponse.from_record(record)


@jarvis_unified_agent_network_router.put(
    "/jarvis_unified_agent_network/{user_id}/{network_id}",
    response_model=JarvisUnifiedAgentNetworkRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update unified agent network record",
    description="Replace an existing unified agent network record with updated data.",
)
async def update_jarvis_unified_agent_network_record(
    user_id: str,
    network_id: str,
    request: JarvisUnifiedAgentNetworkRecord,
) -> JarvisUnifiedAgentNetworkRecordResponse:
    """Update and return a unified agent network record."""
    decoded_id = parse_path_network_id(network_id)

    if normalize_network_id(request.network_id) != normalize_network_id(decoded_id):
        if jarvis_unified_agent_network.network_id_exists(user_id, request.network_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unified agent network record already exists",
            )

    record = jarvis_unified_agent_network.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified agent network record not found",
        )

    return JarvisUnifiedAgentNetworkRecordResponse.from_record(record)


@jarvis_unified_agent_network_router.delete(
    "/jarvis_unified_agent_network/{user_id}/{network_id}",
    response_model=JarvisUnifiedAgentNetworkRecordResponse,
    summary="Delete unified agent network record",
    description="Delete a unified agent network record and return the removed record.",
)
async def delete_jarvis_unified_agent_network_record(
    user_id: str,
    network_id: str,
) -> JarvisUnifiedAgentNetworkRecordResponse:
    """Delete a unified agent network record and return the deleted item."""
    decoded_id = parse_path_network_id(network_id)
    record = jarvis_unified_agent_network.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified agent network record not found",
        )

    return JarvisUnifiedAgentNetworkRecordResponse.from_record(record)
