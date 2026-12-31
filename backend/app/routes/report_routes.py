from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.routes.dependencies import Pool, UserId, limit_changes, limit_reports, require_admin
from app.schemas.report import NewReport, Report, Review, ReviewList
from app.services import report_service

MAX_ID = 2**63

router = APIRouter()


@router.post("/reports", status_code=204, dependencies=[Depends(limit_reports)])
async def send_report(body: NewReport, pool: Pool, user_id: UserId) -> None:
    await report_service.send(pool, user_id, body)


@router.get("/reports")
async def list_own_reports(pool: Pool, user_id: UserId) -> list[Report]:
    return await report_service.list_own(pool, user_id)


@router.get("/admin/reports", dependencies=[Depends(require_admin)])
async def list_reports(
    pool: Pool,
    solved: bool = False,
    before: Annotated[int | None, Query(ge=1, lt=MAX_ID)] = None,
) -> ReviewList:
    return await report_service.list_for_review(pool, solved, before)


@router.patch(
    "/admin/reports/{report_id}",
    status_code=204,
    dependencies=[Depends(require_admin), Depends(limit_changes)],
)
async def review_report(
    report_id: Annotated[int, Path(ge=1, lt=MAX_ID)], body: Review, pool: Pool, user_id: UserId
) -> None:
    await report_service.review(pool, user_id, report_id, body)
