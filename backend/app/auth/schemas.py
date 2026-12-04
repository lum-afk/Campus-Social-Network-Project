"""Request and response shapes for the authentication endpoints."""

from pydantic import BaseModel, Field

from app.auth.models import GlobalRole


class RegisterRequest(BaseModel):
    """What a student sends to create an account."""

    email: str = Field(max_length=254, examples=["layla@university.example"])
    display_name: str = Field(min_length=1, max_length=50, examples=["Layla"])
    password: str = Field(min_length=8, max_length=64, examples=["CampusPass123"])


class RegisterResponse(BaseModel):
    """The new account, plus the verification token that a real email would contain."""

    id: int = Field(examples=[1])
    email: str = Field(examples=["layla@university.example"])
    display_name: str = Field(examples=["Layla"])
    is_verified: bool = Field(examples=[False])
    verification_token: str = Field(
        description="Mock email: returned here instead of being emailed.",
        examples=["kq3V1x9w2Lr8TzYbN0aP5sHf"],
    )


class VerifyRequest(BaseModel):
    """The token from the (mock) verification email."""

    token: str = Field(min_length=1, examples=["kq3V1x9w2Lr8TzYbN0aP5sHf"])


class LoginRequest(BaseModel):
    """Email and password for logging in."""

    email: str = Field(max_length=254, examples=["layla@university.example"])
    password: str = Field(min_length=1, max_length=64, examples=["CampusPass123"])


class TokenResponse(BaseModel):
    """The login token. The browser sends it back as: Authorization: Bearer <token>."""

    access_token: str = Field(examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."])
    token_type: str = Field(default="bearer", examples=["bearer"])


class UserRead(BaseModel):
    """Public details of a user. The password hash is never included."""

    id: int = Field(examples=[1])
    email: str = Field(examples=["layla@university.example"])
    display_name: str = Field(examples=["Layla"])
    global_role: GlobalRole = Field(examples=["student"])
    is_verified: bool = Field(examples=[True])
