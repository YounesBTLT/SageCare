"""Contrats HTTP de l'authentification JWT."""

from pydantic import BaseModel, EmailStr, Field, field_validator

from apps.backend.app.schemas.user import UserRead


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128, repr=False)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserRead


class TokenRefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1, repr=False)


class LogoutRequest(TokenRefreshRequest):
    pass


class AuthErrorDetail(BaseModel):
    code: str
    message: str


class AuthErrorResponse(BaseModel):
    detail: AuthErrorDetail
