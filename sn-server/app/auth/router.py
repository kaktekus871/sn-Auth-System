from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Cookie, HTTPException, Response, status

from app.auth import service
from app.auth.deps import CurrentUserId
from app.auth.schemas import (
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    ResendVerificationRequest,
    TokenResponse,
    UserResponse,
    VerifyEmailRequest,
)
from app.auth.tokens import create_access_token
from app.config import settings
from app.db import Conn
from app.email import send_verification_email

router = APIRouter(prefix="/auth", tags=["auth"])

REFRESH_COOKIE = "refresh_token"
COOKIE_PATH = "/auth"

RefreshCookie = Annotated[str | None, Cookie(alias=REFRESH_COOKIE)]


def set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        REFRESH_COOKIE,
        token,
        max_age=settings.refresh_token_ttl_days * 24 * 3600,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path=COOKIE_PATH,
    )


def clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        REFRESH_COOKIE,
        path=COOKIE_PATH,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
    )


# ---------- Registration ----------

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterRequest, conn: Conn, background: BackgroundTasks):
    try:
        user = await service.create_user(conn, data)
    except service.UserAlreadyExists as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"field": e.field, "message": f"This {e.field} is already taken"},
        )

    token = await service.create_verification_token(conn, user["id"])
    background.add_task(send_verification_email, user["email"], user["username"], token)
    return user


@router.post("/verify-email", status_code=status.HTTP_204_NO_CONTENT)
async def verify_email(data: VerifyEmailRequest, conn: Conn):
    try:
        await service.verify_email(conn, data.token)
    except service.InvalidToken:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired token")


@router.post(
    "/resend-verification",
    response_model=MessageResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def resend_verification(
    data: ResendVerificationRequest, conn: Conn, background: BackgroundTasks
):
    result = await service.resend_verification(conn, data.email)
    if result is not None:
        user, token = result
        background.add_task(send_verification_email, user["email"], user["username"], token)
    # Same response in every case: do not reveal which emails are registered
    return MessageResponse(
        message="If this email is registered and not verified, a new link has been sent"
    )


# ---------- Sessions ----------

@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, conn: Conn, response: Response):
    try:
        user = await service.authenticate(conn, data.login, data.password)
    except service.InvalidCredentials:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid login or password")
    except service.EmailNotVerified:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            detail={"code": "email_not_verified", "message": "Email is not verified"},
        )

    refresh = await service.issue_refresh_token(conn, user["id"])
    set_refresh_cookie(response, refresh)
    return TokenResponse(access_token=create_access_token(user["id"]))


@router.post("/refresh", response_model=TokenResponse)
async def refresh(conn: Conn, response: Response, refresh_token: RefreshCookie = None):
    if not refresh_token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "No refresh token")
    try:
        user_id, new_refresh = await service.rotate_refresh_token(conn, refresh_token)
    except service.InvalidToken:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token")

    set_refresh_cookie(response, new_refresh)
    return TokenResponse(access_token=create_access_token(user_id))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(conn: Conn, response: Response, refresh_token: RefreshCookie = None):
    if refresh_token:
        await service.revoke_refresh_token(conn, refresh_token)
    clear_refresh_cookie(response)


@router.get("/me", response_model=UserResponse)
async def me(user_id: CurrentUserId, conn: Conn):
    user = await service.get_user(conn, user_id)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found")
    return user
