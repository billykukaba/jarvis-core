"""FastAPI routes for the OMNI Core Final Integration.

Final integration layer connecting OMNI AGI Core, autonomous core, unified
memory, unified brain, voice, vision and agent network.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.omni_core_final_integration.omni_core_final_integration_engine import (
    normalize_integration_id,
)
from app.omni_core_final_integration.schemas import (
    OmniCoreFinalIntegrationEngineResponse,
    OmniCoreFinalIntegrationRecord,
    OmniCoreFinalIntegrationRecordResponse,
)
from app.services.engine_registry import omni_core_final_integration

router = APIRouter(tags=["OMNI Core Final Integration"])


def parse_path_integration_id(integration_id: str) -> str:
    """Decode URL path integration IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(integration_id.replace("+", " "))


@router.post(
    "/omni_core_final_integration/{user_id}",
    response_model=OmniCoreFinalIntegrationRecordResponse,
    summary="Create final integration record",
    description=(
        "Create a new OMNI core final integration record for the specified user. "
        "Final integration layer connecting OMNI AGI Core, autonomous core, unified "
        "memory, unified brain, voice, vision and agent network."
    ),
)
async def create_omni_core_final_integration_record(
    user_id: str,
    request: OmniCoreFinalIntegrationRecord,
) -> OmniCoreFinalIntegrationRecordResponse:
    """Create and return a final integration record."""
    if omni_core_final_integration.integration_id_exists(
        user_id,
        request.integration_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Final integration record already exists",
        )

    record = omni_core_final_integration.create_record(user_id, request)
    return OmniCoreFinalIntegrationRecordResponse.from_record(record)


@router.get(
    "/omni_core_final_integration/{user_id}",
    response_model=OmniCoreFinalIntegrationEngineResponse,
    summary="Get all final integration records",
    description=(
        "Return all OMNI core final integration records saved by the specified user. "
        "Final integration layer connecting OMNI AGI Core, autonomous core, unified "
        "memory, unified brain, voice, vision and agent network."
    ),
)
async def get_omni_core_final_integration_records(
    user_id: str,
) -> OmniCoreFinalIntegrationEngineResponse:
    """Return all final integration records for a user."""
    records = omni_core_final_integration.get_records(user_id)
    return OmniCoreFinalIntegrationEngineResponse(
        user_id=user_id,
        omni_core_final_integration_records=[
            OmniCoreFinalIntegrationRecordResponse.from_record(record)
            for record in records
        ],
    )


@router.get(
    "/omni_core_final_integration/{user_id}/{integration_id}",
    response_model=OmniCoreFinalIntegrationRecordResponse,
    summary="Get one final integration record",
    description="Return one final integration record identified by integration ID.",
)
async def get_omni_core_final_integration_record(
    user_id: str,
    integration_id: str,
) -> OmniCoreFinalIntegrationRecordResponse:
    """Return a single final integration record by ID."""
    decoded_id = parse_path_integration_id(integration_id)
    record = omni_core_final_integration.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Final integration record not found",
        )

    return OmniCoreFinalIntegrationRecordResponse.from_record(record)


@router.put(
    "/omni_core_final_integration/{user_id}/{integration_id}",
    response_model=OmniCoreFinalIntegrationRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update final integration record",
    description="Replace an existing final integration record with updated data.",
)
async def update_omni_core_final_integration_record(
    user_id: str,
    integration_id: str,
    request: OmniCoreFinalIntegrationRecord,
) -> OmniCoreFinalIntegrationRecordResponse:
    """Update and return a final integration record."""
    decoded_id = parse_path_integration_id(integration_id)

    if normalize_integration_id(request.integration_id) != normalize_integration_id(
        decoded_id,
    ):
        if omni_core_final_integration.integration_id_exists(
            user_id,
            request.integration_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Final integration record already exists",
            )

    record = omni_core_final_integration.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Final integration record not found",
        )

    return OmniCoreFinalIntegrationRecordResponse.from_record(record)


@router.delete(
    "/omni_core_final_integration/{user_id}/{integration_id}",
    response_model=OmniCoreFinalIntegrationRecordResponse,
    summary="Delete final integration record",
    description="Delete a final integration record and return the removed record.",
)
async def delete_omni_core_final_integration_record(
    user_id: str,
    integration_id: str,
) -> OmniCoreFinalIntegrationRecordResponse:
    """Delete a final integration record and return the deleted item."""
    decoded_id = parse_path_integration_id(integration_id)
    record = omni_core_final_integration.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Final integration record not found",
        )

    return OmniCoreFinalIntegrationRecordResponse.from_record(record)
