import os
from fastapi import Header, HTTPException, status

def require_api_key(x_api_key: str = Header(default=None)):
    """Dependency: validates X-API-Key header against API_KEY env var."""
    expected = os.environ.get("API_KEY")
    if not expected:
        # Auth not configured — skip enforcement (dev mode)
        return
    if x_api_key != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key header",
        )
