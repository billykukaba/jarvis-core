"""FastAPI routes for the OMNI Deployment Manager.

Tracks OMNI deployment environments, backend versions, deployed services,
server status and production readiness.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.omni_deployment_manager.omni_deployment_manager_engine import (
    normalize_deployment_id,
)
from app.omni_deployment_manager.schemas import (
    OmniDeploymentManagerEngineResponse,
    OmniDeploymentManagerRecord,
    OmniDeploymentManagerRecordResponse,
)
from app.services.engine_registry import omni_deployment_manager

router = APIRouter(tags=["OMNI Deployment Manager"])


def parse_path_deployment_id(deployment_id: str) -> str:
    """Decode URL path deployment IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(deployment_id.replace("+", " "))


@router.post(
    "/omni_deployment_manager/{user_id}",
    response_model=OmniDeploymentManagerRecordResponse,
    summary="Create deployment manager record",
    description=(
        "Create a new OMNI deployment manager record for the specified user. "
        "Tracks OMNI deployment environments, backend versions, deployed services, "
        "server status and production readiness."
    ),
)
async def create_omni_deployment_manager_record(
    user_id: str,
    request: OmniDeploymentManagerRecord,
) -> OmniDeploymentManagerRecordResponse:
    """Create and return a deployment manager record."""
    if omni_deployment_manager.deployment_id_exists(
        user_id,
        request.deployment_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Deployment manager record already exists",
        )

    record = omni_deployment_manager.create_record(user_id, request)
    return OmniDeploymentManagerRecordResponse.from_record(record)


@router.get(
    "/omni_deployment_manager/{user_id}",
    response_model=OmniDeploymentManagerEngineResponse,
    summary="Get all deployment manager records",
    description=(
        "Return all OMNI deployment manager records saved by the specified user. "
        "Tracks OMNI deployment environments, backend versions, deployed services, "
        "server status and production readiness."
    ),
)
async def get_omni_deployment_manager_records(
    user_id: str,
) -> OmniDeploymentManagerEngineResponse:
    """Return all deployment manager records for a user."""
    records = omni_deployment_manager.get_records(user_id)
    return OmniDeploymentManagerEngineResponse(
        user_id=user_id,
        omni_deployment_manager_records=[
            OmniDeploymentManagerRecordResponse.from_record(record)
            for record in records
        ],
    )


@router.get(
    "/omni_deployment_manager/{user_id}/{deployment_id}",
    response_model=OmniDeploymentManagerRecordResponse,
    summary="Get one deployment manager record",
    description="Return one deployment manager record identified by deployment ID.",
)
async def get_omni_deployment_manager_record(
    user_id: str,
    deployment_id: str,
) -> OmniDeploymentManagerRecordResponse:
    """Return a single deployment manager record by ID."""
    decoded_id = parse_path_deployment_id(deployment_id)
    record = omni_deployment_manager.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deployment manager record not found",
        )

    return OmniDeploymentManagerRecordResponse.from_record(record)


@router.put(
    "/omni_deployment_manager/{user_id}/{deployment_id}",
    response_model=OmniDeploymentManagerRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update deployment manager record",
    description="Replace an existing deployment manager record with updated data.",
)
async def update_omni_deployment_manager_record(
    user_id: str,
    deployment_id: str,
    request: OmniDeploymentManagerRecord,
) -> OmniDeploymentManagerRecordResponse:
    """Update and return a deployment manager record."""
    decoded_id = parse_path_deployment_id(deployment_id)

    if normalize_deployment_id(request.deployment_id) != normalize_deployment_id(
        decoded_id,
    ):
        if omni_deployment_manager.deployment_id_exists(
            user_id,
            request.deployment_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Deployment manager record already exists",
            )

    record = omni_deployment_manager.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deployment manager record not found",
        )

    return OmniDeploymentManagerRecordResponse.from_record(record)


@router.delete(
    "/omni_deployment_manager/{user_id}/{deployment_id}",
    response_model=OmniDeploymentManagerRecordResponse,
    summary="Delete deployment manager record",
    description="Delete a deployment manager record and return the removed record.",
)
async def delete_omni_deployment_manager_record(
    user_id: str,
    deployment_id: str,
) -> OmniDeploymentManagerRecordResponse:
    """Delete a deployment manager record and return the deleted item."""
    decoded_id = parse_path_deployment_id(deployment_id)
    record = omni_deployment_manager.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deployment manager record not found",
        )

    return OmniDeploymentManagerRecordResponse.from_record(record)
