"""Login and role checks that every protected endpoint reuses."""

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session

from app.auth.models import GlobalRole, User
from app.core.database import get_session
from app.core.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: Session = Depends(get_session),
) -> User:
    """Return the logged-in, verified user, or answer 401.

    The user is read from the database on every request, so a role change
    takes effect at once.
    """
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Not logged in.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user_id = decode_access_token(credentials.credentials)
    user = session.get(User, user_id) if user_id is not None else None
    if user is None or not user.is_verified:
        raise HTTPException(
            status_code=401,
            detail="Login token is invalid or expired.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_role(user: User, *roles: GlobalRole) -> None:
    """Answer 403 unless the user has one of the given global roles."""
    if user.global_role not in roles:
        raise HTTPException(status_code=403, detail="You do not have permission to do this.")
