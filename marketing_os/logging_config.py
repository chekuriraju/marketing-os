import logging
import sys
from datetime import datetime
from typing import Any

from .utils.env import get_env

try:
    from pythonjsonlogger import jsonlogger
    HAS_JSON_LOGGER = True
except ImportError:
    HAS_JSON_LOGGER = False


def setup_logging():
    """Configure structured logging for the application."""
    log_level = get_env("LOG_LEVEL", "INFO").upper()
    app_env = get_env("APP_ENV", "development")
    
    # Create a custom formatter
    if HAS_JSON_LOGGER:
        formatter = jsonlogger.JsonFormatter(
            '%(asctime)s %(name)s %(levelname)s %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    else:
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level))
    
    # Small filter to normalize logger names (strip accidental whitespace)
    class NormalizeLoggerNameFilter(logging.Filter):
        def filter(self, record):
            # Remove any whitespace characters that may have been introduced
            # into the logger name to ensure consistent JSON output.
            if hasattr(record, "name") and isinstance(record.name, str):
                # Collapse all whitespace characters
                record.name = "".join(record.name.split())
            return True

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level))
    console_handler.setFormatter(formatter)
    console_handler.addFilter(NormalizeLoggerNameFilter())
    root_logger.addHandler(console_handler)
    
    # Different logging for production vs development
    if app_env == "production":
        # In production, we might want file logging or external services
        pass
    else:
        # In development, keep it simple with console logging
        logging.getLogger("uvicorn").setLevel(logging.INFO)
        logging.getLogger("fastapi").setLevel(logging.INFO)
    
    return root_logger


def log_mcp_call(tool_name: str, arguments: dict, result: Any, error: Exception = None):
    """Log MCP tool calls with structured data."""
    logger = logging.getLogger("mcp")
    
    log_data = {
        "event": "mcp_tool_call",
        "tool_name": tool_name,
        "arguments": arguments,
        "timestamp": datetime.utcnow().isoformat(),
    }
    
    if error:
        log_data.update({
            "status": "error",
            "error": str(error),
            "error_type": type(error).__name__
        })
        if HAS_JSON_LOGGER:
            logger.error("MCP tool call failed", extra=log_data)
        else:
            logger.error(f"MCP tool call failed: {tool_name} - {error}")
    else:
        log_data.update({
            "status": "success",
            "result": str(result)[:1000]  # Truncate large results
        })
        if HAS_JSON_LOGGER:
            logger.info("MCP tool call successful", extra=log_data)
        else:
            logger.info(f"MCP tool call successful: {tool_name}")


def log_api_request(method: str, path: str, status_code: int, duration_ms: float):
    """Log API requests with performance data."""
    logger = logging.getLogger("api")
    
    log_data = {
        "event": "api_request",
        "method": method,
        "path": path,
        "status_code": status_code,
        "duration_ms": duration_ms,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    if status_code >= 500:
        if HAS_JSON_LOGGER:
            logger.error("API request failed", extra=log_data)
        else:
            logger.error(f"API request failed: {method} {path} - {status_code}")
    elif status_code >= 400:
        if HAS_JSON_LOGGER:
            logger.warning("API request client error", extra=log_data)
        else:
            logger.warning(f"API request client error: {method} {path} - {status_code}")
    else:
        if HAS_JSON_LOGGER:
            logger.info("API request successful", extra=log_data)
        else:
            logger.info(f"API request successful: {method} {path} - {status_code}")