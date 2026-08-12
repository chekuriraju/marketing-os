"""Database module for marketing-os persistence layer."""

from .connection import get_db, init_db, engine as get_engine
from .models import (
    Base,
    EmailEvent,
    Campaign,
    Lead,
    LeadActivity,
)

__all__ = [
    "get_db",
    "init_db", 
    "get_engine",
    "Base",
    "EmailEvent",
    "Campaign",
    "Lead",
    "LeadActivity",
]