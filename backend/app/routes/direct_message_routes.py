from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.routes.dependencies import Pool, UserId, limit_direct_messages
from app.schemas.conversation import NewMessage
from app.schemas.direct_message import DirectMessage, DirectMessages
from app.services import direct_message_service

router = APIRouter(prefix="/connections/{connection_id}/messages")


@router.get("")
async def get_direct_messages(
    connection_id: UUID,
    pool: Pool,
    user_id: UserId,
    before: Annotated[int | None, Query(ge=1, lt=2**63)] = None,
) -> DirectMessages:
    return await direct_message_service.load(pool, connection_id, user_id, before)


@router.post("", status_code=201, dependencies=[Depends(limit_direct_messages)])
async def send_direct_message(
    connection_id: UUID, body: NewMessage, pool: Pool, user_id: UserId
) -> DirectMessage:
    return await direct_message_service.send(pool, connection_id, user_id, body.content)
