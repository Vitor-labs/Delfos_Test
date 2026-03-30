"""Authentication helpers for internal / operational endpoints."""

from fastapi import Header, HTTPException, status

from delfos_api.core.config import AppSettings, get_settings


def verify_internal_seed_access(
    settings: AppSettings, x_internal_token: str | None
) -> None:
    """Reject seed calls when disabled or when a token is required but missing/wrong."""
    if not settings.allow_internal_seed:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found.")
    token = settings.internal_seed_token
    if token is None or token == "":
        return
    if x_internal_token != token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Invalid internal token."
        )


async def ensure_seed_allowed(
    x_internal_token: str | None = Header(default=None, alias="X-Internal-Token"),
) -> None:
    """FastAPI dependency: validate internal seed access using process settings."""
    verify_internal_seed_access(get_settings(), x_internal_token)
