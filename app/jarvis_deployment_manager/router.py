"""FastAPI routes for the Jarvis Deployment Manager.

Tracks Jarvis deployment environments, backend versions, deployed services,
server status and production readiness.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.jarvis_deployment_manager.jarvis_deployment_manager_engine import (
    normalize_deployment_id,
)
from app.jarvis_deployment_manager.schemas import (
    JarvisDeploymentManagerEngineResponse,
    JarvisDeploymentManagerRecord,
    JarvisDeploymentManagerRecordResponse,
)
from app.services.engine_registry import jarvis_deployment_manager

router = APIRouter(tags=["Jarvis Deployment Manager"])


def parse_path_deployment_id(deployment_id: str) -> str:
    """Decode URL path deployment IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(deployment_id.replace("+", " "))


@router.post(
    "/jarvis_deployment_manager/{user_id}",
    response_model=JarvisDeploymentManagerRecordResponse,
    summary="Create deployment manager record",
    description=(
        "Create a new Jarvis deployment manager record for the specified user. "
        "Tracks Jarvis deployment environments, backend versions, deployed services, "
        "server status and production readiness."
    ),
)
async def create_jarvis_deployment_manager_record(
    user_id: str,
    request: JarvisDeploymentManagerRecord,
) -> JarvisDeploymentManagerRecordResponse:
    """Create and return a deployment manager record."""
    if jarvis_deployment_manager.deployment_id_exists(
        user_id,
        request.deployment_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Deployment manager record already exists",
        )

    record = jarvis_deployment_manager.create_record(user_id, request)
    return JarvisDeploymentManagerRecordResponse.from_record(record)


@router.get(
    "/jarvis_deployment_manager/{user_id}",
    response_model=JarvisDeploymentManagerEngineResponse,
    summary="Get all deployment manager records",
    description=(
        "Return all Jarvis deployment manager records saved by the specified user. "
        "Tracks Jarvis deployment environments, backend versions, deployed services, "
        "server status and production readiness."
    ),
)
async def get_jarvis_deployment_manager_records(
    user_id: str,
) -> JarvisDeploymentManagerEngineResponse:
    """Return all deployment manager records for a user."""
    records = jarvis_deployment_manager.get_records(user_id)
    return JarvisDeploymentManagerEngineResponse(
        user_id=user_id,
        jarvis_deployment_manager_records=[
            JarvisDeploymentManagerRecordResponse.from_record(record)
            for record in records
        ],
    )


@router.get(
    "/jarvis_deployment_manager/{user_id}/{deployment_id}",
    response_model=JarvisDeploymentManagerRecordResponse,
    summary="Get one deployment manager record",
    description="Return one deployment manager record identified by deployment ID.",
)
async def get_jarvis_deployment_manager_record(
    user_id: str,
    deployment_id: str,
) -> JarvisDeploymentManagerRecordResponse:
    """Return a single deployment manager record by ID."""
    decoded_id = parse_path_deployment_id(deployment_id)
    record = jarvis_deployment_manager.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deployment manager record not found",
        )

    return JarvisDeploymentManagerRecordResponse.from_record(record)


@router.put(
    "/jarvis_deployment_manager/{user_id}/{deployment_id}",
    response_model=JarvisDeploymentManagerRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update deployment manager record",
    description="Replace an existing deployment manager record with updated data.",
)
async def update_jarvis_deployment_manager_record(
    user_id: str,
    deployment_id: str,
    request: JarvisDeploymentManagerRecord,
) -> JarvisDeploymentManagerRecordResponse:
    """Update and return a deployment manager record."""
    decoded_id = parse_path_deployment_id(deployment_id)

    if normalize_deployment_id(request.deployment_id) != normalize_deployment_id(
        decoded_id,
    ):
        if jarvis_deployment_manager.deployment_id_exists(
            user_id,
            request.deployment_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Deployment manager record already exists",
            )

    record = jarvis_deployment_manager.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deployment manager record not found",
        )

    return JarvisDeploymentManagerRecordResponse.from_record(record)


@router.delete(
    "/jarvis_deployment_manager/{user_id}/{deployment_id}",
    response_model=JarvisDeploymentManagerRecordResponse,
    summary="Delete deployment manager record",
    description="Delete a deployment manager record and return the removed record.",
)
async def delete_jarvis_deployment_manager_record(
    user_id: str,
    deployment_id: str,
) -> JarvisDeploymentManagerRecordResponse:
    """Delete a deployment manager record and return the deleted item."""
    decoded_id = parse_path_deployment_id(deployment_id)
    record = jarvis_deployment_manager.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deployment manager record not found",
        )

    return JarvisDeploymentManagerRecordResponse.from_record(record)
