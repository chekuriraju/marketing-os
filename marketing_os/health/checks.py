import os
from datetime import datetime
from typing import Dict, Any
import requests

from ..utils.env import get_env


def check_sendgrid_connection() -> Dict[str, Any]:
    """Check SendGrid API connection."""
    try:
        api_key = get_env("SENDGRID_API_KEY", required=False)
        if not api_key:
            return {
                "status": "error",
                "message": "SENDGRID_API_KEY not configured",
                "connected": False
            }
        
        # Make a simple API call to test connection
        response = requests.get(
            "https://api.sendgrid.com/v3/user/account",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=5
        )
        
        if response.status_code == 200:
            return {
                "status": "healthy",
                "message": "SendGrid API connection successful",
                "connected": True
            }
        else:
            return {
                "status": "error",
                "message": f"SendGrid API returned status {response.status_code}",
                "connected": False
            }
    except Exception as e:
        return {
            "status": "error",
            "message": f"SendGrid connection failed: {str(e)}",
            "connected": False
        }


def check_marketo_connection() -> Dict[str, Any]:
    """Check Marketo API connection."""
    try:
        base_url = get_env("MARKETO_BASE_URL", required=False)
        client_id = get_env("MARKETO_CLIENT_ID", required=False)
        client_secret = get_env("MARKETO_CLIENT_SECRET", required=False)
        
        if not all([base_url, client_id, client_secret]):
            return {
                "status": "not_configured",
                "message": "Marketo credentials not fully configured",
                "connected": False
            }
        
        # Try to get Marketo authentication token
        response = requests.post(
            f"{base_url}/identity/oauth/token",
            data={
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret
            },
            timeout=5
        )
        
        if response.status_code == 200:
            return {
                "status": "healthy",
                "message": "Marketo API connection successful",
                "connected": True
            }
        else:
            return {
                "status": "error",
                "message": f"Marketo API returned status {response.status_code}",
                "connected": False
            }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Marketo connection failed: {str(e)}",
            "connected": False
        }


def check_database_connection() -> Dict[str, Any]:
    """Check database connection."""
    try:
        database_url = get_env("DATABASE_URL", required=False)
        if not database_url:
            return {
                "status": "not_configured",
                "message": "DATABASE_URL not configured",
                "connected": False
            }
        
        # For SQLite, check if database file exists and is accessible
        if database_url.startswith("sqlite"):
            db_path = database_url.replace("sqlite:///", "")
            if os.path.exists(db_path):
                return {
                    "status": "healthy",
                    "message": "Database connection successful",
                    "connected": True
                }
            else:
                return {
                    "status": "warning",
                    "message": "Database file does not exist yet",
                    "connected": False
                }
        
        # For other databases, we'd implement proper connection checks
        return {
            "status": "not_implemented",
            "message": "Database connection check not implemented for this database type",
            "connected": False
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Database connection failed: {str(e)}",
            "connected": False
        }


def get_health_status() -> Dict[str, Any]:
    """Get basic health status."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "2.0.0"
    }


def get_detailed_health_status() -> Dict[str, Any]:
    """Get detailed health status with all component checks."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "2.0.0",
        "components": {
            "sendgrid": check_sendgrid_connection(),
            "marketo": check_marketo_connection(),
            "database": check_database_connection()
        }
    }