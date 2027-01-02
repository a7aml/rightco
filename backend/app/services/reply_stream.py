import asyncio
import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass

import asyncpg

from app.errors import AppError
from app.schemas.conversation import DoneEvent, ErrorEvent, Reply, ReplyEvent, Status, TextEvent
from app.schemas.handover import Handover
from app.schemas.knowledge import Topic

logger = logging.getLogger(__name__)

OnText = Callable[[str], None]


async def _save_nothing(_conn: asyncpg.Connection, _message_id: int) -> None:
    pass


@dataclass
class Answer:
    """What an agent replies, and how to save anything it learned."""

    reply: str
    status: Status
    # Gets the id of the saved reply.
    save: Callable[[asyncpg.Connection, int], Awaitable[None]] = _save_nothing
    handover: Handover = "none"
    asked_topic: Topic | None = None


# asyncio only keeps weak references to tasks, so running ones are held here.
_running: set[asyncio.Task[None]] = set()


def stream_reply(generate: Callable[[OnText], Awaitable[Reply]]) -> AsyncIterator[ReplyEvent]:
    """Start generating now and return the events.

    The work runs in its own task, so a refresh mid-reply does not cancel it.
    """
    events: asyncio.Queue[ReplyEvent] = asyncio.Queue()

    async def run() -> None:
        try:
            reply = await generate(lambda text: events.put_nowait(TextEvent(text=text)))
            events.put_nowait(DoneEvent(reply=reply))
        except AppError as error:
            events.put_nowait(ErrorEvent(error=error.message))
        except Exception as error:
            # Only the type is logged, because the details can contain the user's words.
            logger.error("Reply failed: %s", type(error).__name__)
            events.put_nowait(ErrorEvent(error="Something went wrong. Please try again."))

    task = asyncio.create_task(run())
    _running.add(task)
    task.add_done_callback(_running.discard)
    return _read(events)


async def _read(events: asyncio.Queue[ReplyEvent]) -> AsyncIterator[ReplyEvent]:
    while True:
        event = await events.get()
        yield event
        if not isinstance(event, TextEvent):
            return
