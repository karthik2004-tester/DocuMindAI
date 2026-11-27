import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import (
    AUTH_REQUIRED,
    DOCUMIND_ALLOWED_USER_ID,
    SUPABASE_ANON_KEY,
    SUPABASE_URL,
)

_bearer_scheme = HTTPBearer(auto_error=False)


def require_authenticated_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> dict:
    if not AUTH_REQUIRED:
        return {"id": "local"}

    if not SUPABASE_URL or not SUPABASE_ANON_KEY or not DOCUMIND_ALLOWED_USER_ID:
        raise HTTPException(
            status_code=503,
            detail="Supabase authentication is not fully configured.",
        )
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Sign in to use DocuMind AI.")

    request = Request(
        f"{SUPABASE_URL}/auth/v1/user",
        headers={
            "apikey": SUPABASE_ANON_KEY,
            "Authorization": f"Bearer {credentials.credentials}",
        },
    )
    try:
        with urlopen(request, timeout=10) as response:
            user = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code in (400, 401, 403):
            raise HTTPException(status_code=401, detail="Your session is invalid or expired.") from exc
        raise HTTPException(status_code=503, detail="Supabase authentication is unavailable.") from exc
    except (URLError, TimeoutError) as exc:
        raise HTTPException(status_code=503, detail="Supabase authentication is unavailable.") from exc
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=503, detail="Supabase returned an invalid auth response.") from exc

    if not isinstance(user, dict) or not isinstance(user.get("id"), str):
        raise HTTPException(status_code=503, detail="Supabase returned an invalid auth response.")
    if user["id"] != DOCUMIND_ALLOWED_USER_ID:
        raise HTTPException(status_code=403, detail="This account is not authorized for this workspace.")
    return user
