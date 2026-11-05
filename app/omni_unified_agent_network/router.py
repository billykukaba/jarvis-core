"""FastAPI routes for the OMNI Unified Agent Network.

Unifies OMNI voice agents, vision agents, memory agents, internet agents,
research agents and autonomous agents into one collaborative agent network.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.omni_unified_agent_network.omni_unified_agent_network_engine import (
    normalize_network_id,
)
from app.omni_unified_agent_network.schemas import (
    OmniUnifiedAgentNetworkEngineResponse,
    OmniUnifiedAgentNetworkRecord,
    OmniUnifiedAgentNetworkRecordResponse,
)
from app.services.engine_registry import omni_unified_agent_network

# Router exposed to FastAPI as omni_unified_agent_network_router in main.py.
omni_unified_agent_network_router = APIRouter(tags=["OMNI Unified Agent Network"])


def parse_path_network_id(network_id: str) -> str:
    """Decode URL path network IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(network_id.replace("+", " "))


@omni_unified_agent_network_router.post(
    "/omni_unified_agent_network/{user_id}",
    response_model=OmniUnifiedAgentNetworkRecordResponse,
    summary="Create unified agent network record",
    description=(
        "Create a new unified agent network record for the specified user. "
        "Unifies OMNI voice agents, vision agents, memory agents, internet "
        "agents, research agents and autonomous agents into one collaborative "
        "agent network."
    ),
)
async def create_omni_unified_agent_network_record(
    user_id: str,
    request: OmniUnifiedAgentNetworkRecord,
) -> OmniUnifiedAgentNetworkRecordResponse:
    """Create and return a unified agent network record."""
    if omni_unified_agent_network.network_id_exists(user_id, request.network_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unified agent network record already exists",
        )

    record = omni_unified_agent_network.create_record(user_id, request)
    return OmniUnifiedAgentNetworkRecordResponse.from_record(record)


@omni_unified_agent_network_router.get(
    "/omni_unified_agent_network/{user_id}",
    response_model=OmniUnifiedAgentNetworkEngineResponse,
    summary="Get all unified agent network records",
    description=(
        "Return all unified agent network records saved by the specified user. "
        "Unifies OMNI voice agents, vision agents, memory agents, internet "
        "agents, research agents and autonomous agents into one collaborative "
        "agent network."
    ),
)
async def get_omni_unified_agent_network_records(
    user_id: str,
) -> OmniUnifiedAgentNetworkEngineResponse:
    """Return all unified agent network records for a user."""
    records = omni_unified_agent_network.get_records(user_id)
    return OmniUnifiedAgentNetworkEngineResponse(
        user_id=user_id,
        omni_unified_agent_network_records=[
            OmniUnifiedAgentNetworkRecordResponse.from_record(record)
            for record in records
        ],
    )


@omni_unified_agent_network_router.get(
    "/omni_unified_agent_network/{user_id}/{network_id}",
    response_model=OmniUnifiedAgentNetworkRecordResponse,
    summary="Get one unified agent network record",
    description="Return one unified agent network record identified by network ID.",
)
async def get_omni_unified_agent_network_record(
    user_id: str,
    network_id: str,
) -> OmniUnifiedAgentNetworkRecordResponse:
    """Return a single unified agent network record by ID."""
    decoded_id = parse_path_network_id(network_id)
    record = omni_unified_agent_network.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified agent network record not found",
        )

    return OmniUnifiedAgentNetworkRecordResponse.from_record(record)


@omni_unified_agent_network_router.put(
    "/omni_unified_agent_network/{user_id}/{network_id}",
    response_model=OmniUnifiedAgentNetworkRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update unified agent network record",
    description="Replace an existing unified agent network record with updated data.",
)
async def update_omni_unified_agent_network_record(
    user_id: str,
    network_id: str,
    request: OmniUnifiedAgentNetworkRecord,
) -> OmniUnifiedAgentNetworkRecordResponse:
    """Update and return a unified agent network record."""
    decoded_id = parse_path_network_id(network_id)

    if normalize_network_id(request.network_id) != normalize_network_id(decoded_id):
        if omni_unified_agent_network.network_id_exists(user_id, request.network_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unified agent network record already exists",
            )

    record = omni_unified_agent_network.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified agent network record not found",
        )

    return OmniUnifiedAgentNetworkRecordResponse.from_record(record)


@omni_unified_agent_network_router.delete(
    "/omni_unified_agent_network/{user_id}/{network_id}",
    response_model=OmniUnifiedAgentNetworkRecordResponse,
    summary="Delete unified agent network record",
    description="Delete a unified agent network record and return the removed record.",
)
async def delete_omni_unified_agent_network_record(
    user_id: str,
    network_id: str,
) -> OmniUnifiedAgentNetworkRecordResponse:
    """Delete a unified agent network record and return the deleted item."""
    decoded_id = parse_path_network_id(network_id)
    record = omni_unified_agent_network.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified agent network record not found",
        )

    return OmniUnifiedAgentNetworkRecordResponse.from_record(record)
