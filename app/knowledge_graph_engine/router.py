"""FastAPI routes for the Knowledge Graph Engine.

Builds and manages connected knowledge relationships between users, projects,
memories, goals, agents and concepts inside Jarvis.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.knowledge_graph_engine.knowledge_graph_engine_engine import normalize_graph_id
from app.knowledge_graph_engine.schemas import (
    KnowledgeGraphEngineResponse,
    KnowledgeGraphRecord,
    KnowledgeGraphRecordResponse,
)
from app.services.engine_registry import knowledge_graph_engine

# Router exposed to FastAPI as knowledge_graph_engine_router in main.py.
knowledge_graph_engine_router = APIRouter(tags=["Knowledge Graph Engine"])


def parse_path_graph_id(graph_id: str) -> str:
    """Decode URL path graph IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(graph_id.replace("+", " "))


@knowledge_graph_engine_router.post(
    "/knowledge_graph_engine/{user_id}",
    response_model=KnowledgeGraphRecordResponse,
    summary="Create knowledge graph record",
    description=(
        "Create a new knowledge graph record for the specified user. "
        "Builds and manages connected knowledge relationships between users, "
        "projects, memories, goals, agents and concepts inside Jarvis."
    ),
)
async def create_knowledge_graph_record(
    user_id: str,
    request: KnowledgeGraphRecord,
) -> KnowledgeGraphRecordResponse:
    """Create and return a knowledge graph record."""
    if knowledge_graph_engine.graph_id_exists(user_id, request.graph_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Knowledge graph record already exists",
        )

    record = knowledge_graph_engine.create_record(user_id, request)
    return KnowledgeGraphRecordResponse.from_record(record)


@knowledge_graph_engine_router.get(
    "/knowledge_graph_engine/{user_id}",
    response_model=KnowledgeGraphEngineResponse,
    summary="Get all knowledge graph records",
    description=(
        "Return all knowledge graph records saved by the specified user. "
        "Builds and manages connected knowledge relationships between users, "
        "projects, memories, goals, agents and concepts inside Jarvis."
    ),
)
async def get_knowledge_graph_records(
    user_id: str,
) -> KnowledgeGraphEngineResponse:
    """Return all knowledge graph records for a user."""
    records = knowledge_graph_engine.get_records(user_id)
    return KnowledgeGraphEngineResponse(
        user_id=user_id,
        knowledge_graph_records=[
            KnowledgeGraphRecordResponse.from_record(record) for record in records
        ],
    )


@knowledge_graph_engine_router.get(
    "/knowledge_graph_engine/{user_id}/{graph_id}",
    response_model=KnowledgeGraphRecordResponse,
    summary="Get one knowledge graph record",
    description="Return one knowledge graph record identified by graph ID.",
)
async def get_knowledge_graph_record(
    user_id: str,
    graph_id: str,
) -> KnowledgeGraphRecordResponse:
    """Return a single knowledge graph record by ID."""
    decoded_id = parse_path_graph_id(graph_id)
    record = knowledge_graph_engine.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge graph record not found",
        )

    return KnowledgeGraphRecordResponse.from_record(record)


@knowledge_graph_engine_router.put(
    "/knowledge_graph_engine/{user_id}/{graph_id}",
    response_model=KnowledgeGraphRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update knowledge graph record",
    description="Replace an existing knowledge graph record with updated data.",
)
async def update_knowledge_graph_record(
    user_id: str,
    graph_id: str,
    request: KnowledgeGraphRecord,
) -> KnowledgeGraphRecordResponse:
    """Update and return a knowledge graph record."""
    decoded_id = parse_path_graph_id(graph_id)

    if normalize_graph_id(request.graph_id) != normalize_graph_id(decoded_id):
        if knowledge_graph_engine.graph_id_exists(user_id, request.graph_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Knowledge graph record already exists",
            )

    record = knowledge_graph_engine.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge graph record not found",
        )

    return KnowledgeGraphRecordResponse.from_record(record)


@knowledge_graph_engine_router.delete(
    "/knowledge_graph_engine/{user_id}/{graph_id}",
    response_model=KnowledgeGraphRecordResponse,
    summary="Delete knowledge graph record",
    description="Delete a knowledge graph record and return the removed record.",
)
async def delete_knowledge_graph_record(
    user_id: str,
    graph_id: str,
) -> KnowledgeGraphRecordResponse:
    """Delete a knowledge graph record and return the deleted item."""
    decoded_id = parse_path_graph_id(graph_id)
    record = knowledge_graph_engine.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge graph record not found",
        )

    return KnowledgeGraphRecordResponse.from_record(record)
