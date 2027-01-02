from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Response

from app.config import get_settings
from app.routes.dependencies import ClientIp, Pool, UserId, limit_changes, require_our_frontend
from app.schemas.auth import LoginRequest, Session, SignupRequest
from app.services import auth_service, demo_service
from app.services.auth_service import REFRESH_LIFETIME, Tokens

COOKIE = "rightco_refresh"
COOKIE_PATH = "/api/auth"

RefreshCookie = Annotated[str | None, Cookie(alias=COOKIE)]

router = APIRouter(prefix="/auth", dependencies=[Depends(require_our_frontend)])


def send_tokens(response: Response, tokens: Tokens) -> Session:
    if tokens.refresh_token:
        response.set_cookie(
            COOKIE,
            tokens.refresh_token,
            max_age=int(REFRESH_LIFETIME.total_seconds()),
            path=COOKIE_PATH,
            secure=get_settings().cookie_secure,
            httponly=True,
            samesite="lax",
        )
    return tokens.session


def clear_cookie(response: Response) -> None:
    response.delete_cookie(
        COOKIE,
        path=COOKIE_PATH,
        secure=get_settings().cookie_secure,
        httponly=True,
        samesite="lax",
    )


@router.post("/signup", status_code=201)
async def sign_up(body: SignupRequest, response: Response, pool: Pool, ip: ClientIp) -> Session:
    return send_tokens(response, await auth_service.sign_up(pool, body, ip))


@router.post("/demo", status_code=201)
async def start_demo(response: Response, pool: Pool, ip: ClientIp) -> Session:
    return send_tokens(response, await demo_service.start(pool, ip))


@router.post("/login")
async def log_in(body: LoginRequest, response: Response, pool: Pool, ip: ClientIp) -> Session:
    return send_tokens(response, await auth_service.log_in(pool, body, ip))


@router.post("/refresh")
async def refresh(
    response: Response, pool: Pool, ip: ClientIp, refresh_token: RefreshCookie = None
) -> Session:
    return send_tokens(response, await auth_service.refresh(pool, refresh_token, ip))


@router.post("/logout", status_code=204)
async def log_out(
    response: Response, pool: Pool, ip: ClientIp, refresh_token: RefreshCookie = None
) -> None:
    await auth_service.log_out(pool, refresh_token, ip)
    clear_cookie(response)


@router.post("/logout-all", status_code=204, dependencies=[Depends(limit_changes)])
async def log_out_everywhere(response: Response, pool: Pool, user_id: UserId) -> None:
    await auth_service.log_out_everywhere(pool, user_id)
    clear_cookie(response)
