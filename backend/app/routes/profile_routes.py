from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Path

from app.routes.dependencies import OpenAI, Pool, UserId, limit_changes, limit_confirmations
from app.schemas.knowledge import Topic
from app.schemas.profile import Profile, SummaryEdit
from app.services import profile_service

router = APIRouter(prefix="/conversations/{conversation_id}/profile")


@router.get("")
async def get_profile(conversation_id: UUID, pool: Pool, user_id: UserId) -> Profile:
    return await profile_service.load(pool, conversation_id, user_id)


@router.patch("/{topic}", status_code=204, dependencies=[Depends(limit_changes)])
async def edit_summary(
    conversation_id: UUID, topic: Topic, body: SummaryEdit, pool: Pool, user_id: UserId
) -> None:
    await profile_service.edit(pool, conversation_id, user_id, topic, body.summary)


@router.post("/changes/{change_id}/undo", status_code=204, dependencies=[Depends(limit_changes)])
async def undo_change(
    conversation_id: UUID,
    change_id: Annotated[int, Path(ge=1, lt=2**63)],
    pool: Pool,
    user_id: UserId,
) -> None:
    await profile_service.undo(pool, conversation_id, user_id, change_id)


@router.post("/confirm", status_code=204, dependencies=[Depends(limit_confirmations)])
async def confirm_profile(
    conversation_id: UUID, pool: Pool, openai: OpenAI, user_id: UserId
) -> None:
    await profile_service.confirm(pool, openai, conversation_id, user_id)
