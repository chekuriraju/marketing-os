import os
import logging
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

logger = logging.getLogger(__name__)

def get_env(key: str, default: Optional[str] = None, required: bool = False) -> Optional[str]:
    """
    Read an environment variable at call-time.
    If required and missing/empty, logs an error and raises EnvironmentError.
    """
    val = os.getenv(key, default)
    if required and (val is None or val == ""):
        logger.error("Missing required environment variable: %s", key)
        raise EnvironmentError(f"Missing required environment variable: {key}")
    return val

def get_env_int(key: str, default: Optional[int] = None, required: bool = False) -> Optional[int]:
    """
    Read an integer environment variable at call-time.
    Raises ValueError if conversion fails.
    """
    val = get_env(key, default=None, required=required)
    if val is None or val == "":
        return default
    try:
        return int(val)
    except (TypeError, ValueError):
        logger.error("Environment variable %s must be an integer, got %r", key, val)
        raise
