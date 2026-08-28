from __future__ import annotations

from fastapi import Header


def get_current_user_id(x_user_id: str | None = Header(default=None)) -> str:
    """Placeholder for real auth: identifies the caller from an X-User-Id
    header, defaulting to a shared anonymous bucket. A production deployment
    would replace this with JWT/session-based auth.
    """
    return x_user_id or "anonymous"
