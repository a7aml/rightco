from uuid import UUID

from fastapi import APIRouter, Depends

from app.routes.dependencies import (
    OpenAI,
    Pool,
    UserId,
    limit_changes,
    limit_messages,
    limit_searches,
)
from app.schemas.cofounder import Cofounders, ConnectRequest, Overview
from app.schemas.interview import SampleTurn
from app.schemas.shared_profile import SharedProfile
from app.services import connection_service, profile_service, sample_service, search_service

router = APIRouter()


@router.get("/cofounders")
async def get_cofounders(pool: Pool, user_id: UserId) -> Cofounders:
    return await connection_service.load(pool, user_id)


@router.post("/cofounders/search", dependencies=[Depends(limit_searches)])
async def search_cofounders(pool: Pool, openai: OpenAI, user_id: UserId) -> Cofounders:
    await search_service.search(pool, openai, user_id)
    return await connection_service.load(pool, user_id)


@router.get("/shared-profile")
async def get_shared_profile(pool: Pool, user_id: UserId) -> SharedProfile | None:
    """What the user shares, exactly as other people read it."""
    return await profile_service.load_shared(pool, user_id)


@router.get("/cofounders/{person_id}")
async def get_overview(person_id: UUID, pool: Pool, user_id: UserId) -> Overview:
    return await connection_service.load_overview(pool, user_id, person_id)


@router.post("/connections", status_code=204, dependencies=[Depends(limit_changes)])
async def connect(body: ConnectRequest, pool: Pool, user_id: UserId) -> None:
    await connection_service.connect(pool, user_id, body.person_id)


@router.post(
    "/connections/{connection_id}/accept", status_code=204, dependencies=[Depends(limit_changes)]
)
async def accept(connection_id: UUID, pool: Pool, user_id: UserId) -> None:
    await connection_service.answer_request(pool, user_id, connection_id, accept=True)


@router.post(
    "/connections/{connection_id}/decline", status_code=204, dependencies=[Depends(limit_changes)]
)
async def decline(connection_id: UUID, pool: Pool, user_id: UserId) -> None:
    await connection_service.answer_request(pool, user_id, connection_id, accept=False)


@router.post(
    "/connections/{connection_id}/sample-answer",
    status_code=204,
    dependencies=[Depends(limit_messages)],
)
async def answer_for_sample(
    connection_id: UUID, pool: Pool, openai: OpenAI, user_id: UserId
) -> None:
    await sample_service.answer(pool, openai, user_id, connection_id)


@router.get("/connections/{connection_id}/sample-interview")
async def get_sample_interview(
    connection_id: UUID, pool: Pool, user_id: UserId
) -> list[SampleTurn]:
    return await sample_service.load_interview(pool, user_id, connection_id)


@router.post(
    "/connections/{connection_id}/confirm", status_code=204, dependencies=[Depends(limit_changes)]
)
async def confirm(connection_id: UUID, pool: Pool, user_id: UserId) -> None:
    await connection_service.decide(pool, user_id, connection_id, accept=True)


@router.post(
    "/connections/{connection_id}/reject", status_code=204, dependencies=[Depends(limit_changes)]
)
async def reject(connection_id: UUID, pool: Pool, user_id: UserId) -> None:
    await connection_service.decide(pool, user_id, connection_id, accept=False)


@router.post(
    "/connections/{connection_id}/end", status_code=204, dependencies=[Depends(limit_changes)]
)
async def end(connection_id: UUID, pool: Pool, user_id: UserId) -> None:
    await connection_service.end(pool, user_id, connection_id)
