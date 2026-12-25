from uuid import UUID

from fastapi import APIRouter

from app.routes.dependencies import Pool
from app.schemas.knowledge import Topic
from app.schemas.profile import Profile, SummaryEdit
from app.services import profile_service

router = APIRouter(prefix="/conversations/{conversation_id}/profile")


@router.get("")
async def get_profile(conversation_id: UUID, pool: Pool) -> Profile:
    return await profile_service.load(pool, conversation_id)


@router.patch("/{topic}", status_code=204)
async def edit_summary(conversation_id: UUID, topic: Topic, body: SummaryEdit, pool: Pool) -> None:
    await profile_service.edit(pool, conversation_id, topic, body.summary)


@router.post("/confirm", status_code=204)
async def confirm_profile(conversation_id: UUID, pool: Pool) -> None:
    await profile_service.confirm(pool, conversation_id)
