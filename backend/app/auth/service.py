"""Rules for registering, verifying and logging in users (FR-01)."""

import secrets

from fastapi import HTTPException
from sqlmodel import Session, select

from app.auth.models import User
from app.auth.schemas import RegisterRequest
from app.core.config import settings
from app.core.security import BCRYPT_MAX_BYTES, check_password, hash_password


def normalize_email(email: str) -> str:
    """Trim spaces and use lowercase, so one address is always stored the same way."""
    return email.strip().lower()


def allowed_domains() -> set[str]:
    """Return the approved university domains from the ALLOWED_EMAIL_DOMAINS setting."""
    domains = settings.allowed_email_domains.split(",")
    return {domain.strip().lower() for domain in domains if domain.strip()}


def is_university_email(email: str) -> bool:
    """Return True if the email has exactly one @, a name before it and an approved domain after it."""
    if email.count("@") != 1 or " " in email:
        return False
    name, domain = email.split("@")
    return bool(name) and domain in allowed_domains()


def get_user_by_email(session: Session, email: str) -> User | None:
    """Find a user by email, or return None."""
    return session.exec(select(User).where(User.email == normalize_email(email))).first()


def register_user(session: Session, data: RegisterRequest) -> User:
    """Create an unverified student account and a one-time verification token."""
    email = normalize_email(data.email)
    display_name = data.display_name.strip()

    if not is_university_email(email):
        raise HTTPException(status_code=422, detail="Use your university email address.")
    if not display_name:
        raise HTTPException(status_code=422, detail="Display name must not be empty.")
    if len(data.password.encode("utf-8")) > BCRYPT_MAX_BYTES:
        raise HTTPException(
            status_code=422,
            detail="Password is too long. Some characters, such as emoji, count as several.",
        )
    if get_user_by_email(session, email) is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user = User(
        email=email,
        display_name=display_name,
        password_hash=hash_password(data.password),
        verification_token=secrets.token_urlsafe(24),
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def verify_user(session: Session, token: str) -> User:
    """Mark the account with this token as verified. Each token works only once."""
    user = session.exec(select(User).where(User.verification_token == token)).first()
    if user is None:
        raise HTTPException(status_code=404, detail="Verification link is invalid or already used.")

    user.is_verified = True
    user.verification_token = None
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def authenticate_user(session: Session, email: str, password: str) -> User:
    """Return the user if the email and password are correct and the account is verified."""
    user = get_user_by_email(session, email)
    if user is None or not check_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password.")
    if not user.is_verified:
        raise HTTPException(status_code=403, detail="Verify your email before logging in.")
    return user
