from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.routes.dependencies import Pool, UserId, limit_changes, limit_direct_messages
from app.schemas.conversation import NewMessage
from app.schemas.direct_message import DirectChat, DirectMessage, DirectMessages, ReadUpTo
from app.services import direct_message_service

router = APIRouter()
MESSAGES = "/connections/{connection_id}/messages"


@router.get("/chats")
async def list_chats(pool: Pool, user_id: UserId) -> list[DirectChat]:
    return await direct_message_service.list_chats(pool, user_id)


@router.get(MESSAGES)
async def get_direct_messages(
    connection_id: UUID,
    pool: Pool,
    user_id: UserId,
    before: Annotated[int | None, Query(ge=1, lt=2**63)] = None,
) -> DirectMessages:
    return await direct_message_service.load(pool, connection_id, user_id, before)


@router.post(MESSAGES, status_code=201, dependencies=[Depends(limit_direct_messages)])
async def send_direct_message(
    connection_id: UUID, body: NewMessage, pool: Pool, user_id: UserId
) -> DirectMessage:
    return await direct_message_service.send(pool, connection_id, user_id, body.content)


@router.post(MESSAGES + "/read", status_code=204, dependencies=[Depends(limit_changes)])
async def mark_read(connection_id: UUID, body: ReadUpTo, pool: Pool, user_id: UserId) -> None:
    await direct_message_service.mark_read(pool, connection_id, user_id, body.message_id)
