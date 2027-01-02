"""
ReportForge AI - Security & Authentication Dependency
Validates Supabase JWTs and extracts authenticated caller identities.
"""

from starlette.concurrency import run_in_threadpool
from typing import Optional, Dict, Any
from fastapi import Depends, Header, HTTPException, status
from apps.api.core.config import settings
from apps.api.core.database import db_manager


async def get_current_user_optional(
    authorization: Optional[str] = Header(None)
) -> Optional[Dict[str, Any]]:
    """
    Validates Supabase Bearer token if provided.
    Extracts authenticated user identity from Supabase or valid dev session.
    """
    if not authorization:
        return None

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format. Expected 'Bearer <token>'."
        )

    token = authorization.removeprefix("Bearer ").strip()
    client = db_manager.client
    if client and token:
        try:
            response = await run_in_threadpool(client.auth.get_user, token)
            if response and response.user:
                user = response.user
                return {"id": user.id, "email": user.email, "metadata": user.user_metadata or {}}
        except Exception:
            pass

    if settings.environment in {"development", "test"} and not client:
        import uuid
        try:
            uuid.UUID(token)
        except ValueError:
            if not token.startswith(("test-", "usr_", "demo_")):
                raise HTTPException(status_code=401, detail="Expired or invalid bearer token.")
        return {"id": token, "email": f"{token[:8]}@university.edu", "metadata": {"role": "student"}}

    raise HTTPException(status_code=401, detail="Please sign in again.")


async def get_current_user(
    authorization: Optional[str] = Header(None)
) -> Dict[str, Any]:
    """
    Strict authentication dependency.
    Requires valid Supabase Bearer token or authenticated caller identity.
    """
    user = await get_current_user_optional(authorization)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in to access this resource."
        )
    return user


async def require_workspace_user(user=Depends(get_current_user_optional)):
    """Keep the offline development workspace usable without Supabase."""
    if user is None and settings.environment not in {"development", "test"}:
        raise HTTPException(status_code=401, detail="Sign in to access this workspace.")
    return user
