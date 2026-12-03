from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth.tokens import decode_access_token

bearer = HTTPBearer(auto_error=False)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user_id(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> int:
    if creds is None:
        raise _unauthorized("Not authenticated")
    try:
        return decode_access_token(creds.credentials)
    except jwt.InvalidTokenError:
        raise _unauthorized("Invalid or expired token")


CurrentUserId = Annotated[int, Depends(get_current_user_id)]
