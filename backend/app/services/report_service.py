import logging
from uuid import UUID

import asyncpg

from app.errors import AppError
from app.models import report_model
from app.schemas.report import NewReport, Report, Review, ReviewList

logger = logging.getLogger(__name__)

MAX_COPIED_MESSAGES = 20
MAX_OWN_REPORTS = 50
PAGE_SIZE = 20


async def send(pool: asyncpg.Pool, user_id: UUID, report: NewReport) -> None:
    """Hand a problem to a person. Right.co AI can suggest this, but never do it."""
    async with pool.acquire() as conn:
        if report.person_id and not await report_model.knows(conn, user_id, report.person_id):
            raise AppError(404, "We could not find this co-founder.")
        await report_model.add(
            conn,
            user_id,
            report.category,
            report.details,
            report.person_id,
            MAX_COPIED_MESSAGES if report.include_messages else 0,
        )


async def list_own(pool: asyncpg.Pool, user_id: UUID) -> list[Report]:
    async with pool.acquire() as conn:
        return await report_model.list_own(conn, user_id, MAX_OWN_REPORTS)


async def list_for_review(pool: asyncpg.Pool, solved: bool, before: int | None) -> ReviewList:
    async with pool.acquire() as conn:
        reports = await report_model.list_for_review(conn, solved, PAGE_SIZE + 1, before)
    return ReviewList(reports=reports[:PAGE_SIZE], has_more=len(reports) > PAGE_SIZE)


async def review(pool: asyncpg.Pool, admin_id: UUID, report_id: int, change: Review) -> None:
    async with pool.acquire() as conn:
        if not await report_model.review(conn, report_id, change.status, change.answer):
            raise AppError(404, "We could not find this report.")
    logger.warning("Admin %s changed report %s to %s", admin_id, report_id, change.status)
