"""FastAPI routes for the Jarvis Core Final Integration.

Final integration layer connecting Jarvis AGI Core, autonomous core, unified
memory, unified brain, voice, vision and agent network.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.jarvis_core_final_integration.jarvis_core_final_integration_engine import (
    normalize_integration_id,
)
from app.jarvis_core_final_integration.schemas import (
    JarvisCoreFinalIntegrationEngineResponse,
    JarvisCoreFinalIntegrationRecord,
    JarvisCoreFinalIntegrationRecordResponse,
)
from app.services.engine_registry import jarvis_core_final_integration

router = APIRouter(tags=["Jarvis Core Final Integration"])


def parse_path_integration_id(integration_id: str) -> str:
    """Decode URL path integration IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(integration_id.replace("+", " "))


@router.post(
    "/jarvis_core_final_integration/{user_id}",
    response_model=JarvisCoreFinalIntegrationRecordResponse,
    summary="Create final integration record",
    description=(
        "Create a new Jarvis core final integration record for the specified user. "
        "Final integration layer connecting Jarvis AGI Core, autonomous core, unified "
        "memory, unified brain, voice, vision and agent network."
    ),
)
async def create_jarvis_core_final_integration_record(
    user_id: str,
    request: JarvisCoreFinalIntegrationRecord,
) -> JarvisCoreFinalIntegrationRecordResponse:
    """Create and return a final integration record."""
    if jarvis_core_final_integration.integration_id_exists(
        user_id,
        request.integration_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Final integration record already exists",
        )

    record = jarvis_core_final_integration.create_record(user_id, request)
    return JarvisCoreFinalIntegrationRecordResponse.from_record(record)


@router.get(
    "/jarvis_core_final_integration/{user_id}",
    response_model=JarvisCoreFinalIntegrationEngineResponse,
    summary="Get all final integration records",
    description=(
        "Return all Jarvis core final integration records saved by the specified user. "
        "Final integration layer connecting Jarvis AGI Core, autonomous core, unified "
        "memory, unified brain, voice, vision and agent network."
    ),
)
async def get_jarvis_core_final_integration_records(
    user_id: str,
) -> JarvisCoreFinalIntegrationEngineResponse:
    """Return all final integration records for a user."""
    records = jarvis_core_final_integration.get_records(user_id)
    return JarvisCoreFinalIntegrationEngineResponse(
        user_id=user_id,
        jarvis_core_final_integration_records=[
            JarvisCoreFinalIntegrationRecordResponse.from_record(record)
            for record in records
        ],
    )


@router.get(
    "/jarvis_core_final_integration/{user_id}/{integration_id}",
    response_model=JarvisCoreFinalIntegrationRecordResponse,
    summary="Get one final integration record",
    description="Return one final integration record identified by integration ID.",
)
async def get_jarvis_core_final_integration_record(
    user_id: str,
    integration_id: str,
) -> JarvisCoreFinalIntegrationRecordResponse:
    """Return a single final integration record by ID."""
    decoded_id = parse_path_integration_id(integration_id)
    record = jarvis_core_final_integration.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Final integration record not found",
        )

    return JarvisCoreFinalIntegrationRecordResponse.from_record(record)


@router.put(
    "/jarvis_core_final_integration/{user_id}/{integration_id}",
    response_model=JarvisCoreFinalIntegrationRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update final integration record",
    description="Replace an existing final integration record with updated data.",
)
async def update_jarvis_core_final_integration_record(
    user_id: str,
    integration_id: str,
    request: JarvisCoreFinalIntegrationRecord,
) -> JarvisCoreFinalIntegrationRecordResponse:
    """Update and return a final integration record."""
    decoded_id = parse_path_integration_id(integration_id)

    if normalize_integration_id(request.integration_id) != normalize_integration_id(
        decoded_id,
    ):
        if jarvis_core_final_integration.integration_id_exists(
            user_id,
            request.integration_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Final integration record already exists",
            )

    record = jarvis_core_final_integration.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Final integration record not found",
        )

    return JarvisCoreFinalIntegrationRecordResponse.from_record(record)


@router.delete(
    "/jarvis_core_final_integration/{user_id}/{integration_id}",
    response_model=JarvisCoreFinalIntegrationRecordResponse,
    summary="Delete final integration record",
    description="Delete a final integration record and return the removed record.",
)
async def delete_jarvis_core_final_integration_record(
    user_id: str,
    integration_id: str,
) -> JarvisCoreFinalIntegrationRecordResponse:
    """Delete a final integration record and return the deleted item."""
    decoded_id = parse_path_integration_id(integration_id)
    record = jarvis_core_final_integration.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Final integration record not found",
        )

    return JarvisCoreFinalIntegrationRecordResponse.from_record(record)
