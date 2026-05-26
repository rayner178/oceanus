from datetime import datetime

from pydantic import BaseModel, ConfigDict


class LoginRequest(BaseModel):
    organization_slug: str
    email: str
    password: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    organization_id: str
    token_type: str = "bearer"
    expires_at: datetime


class RefreshRequest(BaseModel):
    refresh_token: str


class AuthenticatedUser(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    email: str
    full_name: str
    roles: list[str] = []


class LogoutRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    email: str
    organization_slug: str


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

