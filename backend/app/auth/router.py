"""Authentication endpoints: register, verify, login and the current user (FR-01)."""

from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.auth import service
from app.auth.models import User
from app.auth.schemas import (
    LoginRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
    UserRead,
    VerifyRequest,
)
from app.core.database import get_session
from app.core.deps import get_current_user
from app.core.security import create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    status_code=201,
    response_model=RegisterResponse,
    summary="Register a student account",
    responses={
        409: {"description": "An account with this email already exists"},
        422: {"description": "Invalid input, or not an approved university email"},
    },
)
def register(data: RegisterRequest, session: Session = Depends(get_session)):
    """Create an unverified student account. No login needed.

    Mock email: the verification token is returned here instead of being emailed.
    """
    return service.register_user(session, data)


@router.post(
    "/verify",
    response_model=UserRead,
    summary="Verify an email address",
    responses={404: {"description": "Token is invalid or already used"}},
)
def verify(data: VerifyRequest, session: Session = Depends(get_session)):
    """Mark the account as verified, using the token from the (mock) email. No login needed."""
    return service.verify_user(session, data.token)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in",
    responses={
        401: {"description": "Incorrect email or password"},
        403: {"description": "Email not verified yet"},
    },
)
def login(data: LoginRequest, session: Session = Depends(get_session)):
    """Check the email and password, and return a login token valid for 60 minutes.

    Logging out means the browser deletes this token.
    """
    user = service.authenticate_user(session, data.email, data.password)
    return TokenResponse(access_token=create_access_token(user.id))


@router.get(
    "/me",
    response_model=UserRead,
    summary="Get my account",
    responses={401: {"description": "Not logged in, or the token is invalid or expired"}},
)
def read_me(user: User = Depends(get_current_user)):
    """Return the logged-in user's own details. Requires login (any role)."""
    return user
