"""Routes JWT : connexion, rotation et révocation."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from apps.backend.app.api.dependencies import get_current_user, get_db
from apps.backend.app.schemas.auth import LoginRequest, LogoutRequest, TokenRefreshRequest, TokenResponse
from apps.backend.app.schemas.user import CurrentUserPasswordUpdate, CurrentUserProfileUpdate, UserRead
from apps.backend.app.services import auth_service, user_service
from database.models import User


router = APIRouter(tags=["Authentication"])
Db = Annotated[Session, Depends(get_db)]


def _client_metadata(request: Request) -> tuple[str | None, str | None]:
    return (
        request.client.host if request.client else None,
        request.headers.get("user-agent"),
    )


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Db):
    ip, agent = _client_metadata(request)
    return auth_service.login_user(db, str(payload.email), payload.password, ip, agent)


@router.post("/auth/refresh", response_model=TokenResponse)
def refresh(payload: TokenRefreshRequest, request: Request, db: Db):
    ip, agent = _client_metadata(request)
    return auth_service.refresh_access_token(db, payload.refresh_token, ip, agent)


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(payload: LogoutRequest, db: Db) -> Response:
    auth_service.logout_user(db, payload.refresh_token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/auth/logout-all")
def logout_all(
    db: Db, user: Annotated[User, Depends(get_current_user)]
) -> dict[str, int | str]:
    count = auth_service.logout_all_sessions(db, user)
    return {"status": "ok", "revoked_sessions": count}


@router.get("/users/me", response_model=UserRead)
def users_me(user: Annotated[User, Depends(get_current_user)]) -> User:
    return user


@router.patch("/users/me", response_model=UserRead)
def update_users_me(payload: CurrentUserProfileUpdate, db: Db, user: Annotated[User, Depends(get_current_user)]) -> User:
    return user_service.update_current_user_profile(db, user, payload)


@router.patch("/users/me/password", status_code=status.HTTP_204_NO_CONTENT)
def update_users_me_password(payload: CurrentUserPasswordUpdate, db: Db, user: Annotated[User, Depends(get_current_user)]) -> Response:
    user_service.change_current_user_password(db, user, payload)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
