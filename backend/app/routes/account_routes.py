from fastapi import APIRouter, Depends, Response

from app.routes.auth_routes import clear_cookie
from app.routes.dependencies import Pool, UserId, limit_deletions, limit_exports
from app.schemas.auth import PasswordCheck
from app.services import account_service

router = APIRouter(prefix="/account")


@router.get("/export", dependencies=[Depends(limit_exports)])
async def export_account(pool: Pool, user_id: UserId) -> Response:
    data = await account_service.export(pool, user_id)
    headers = {
        "Content-Disposition": 'attachment; filename="rightco-data.json"',
        "Cache-Control": "no-store",
    }
    return Response(data, media_type="application/json", headers=headers)


@router.post("/delete", status_code=204, dependencies=[Depends(limit_deletions)])
async def delete_account(
    body: PasswordCheck, response: Response, pool: Pool, user_id: UserId
) -> None:
    await account_service.delete(pool, user_id, body.password.get_secret_value())
    clear_cookie(response)
