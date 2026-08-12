import time
from typing import Any, Dict, List, Optional
from datetime import datetime
from ..database.event_repository import EmailEventRepository


class SendGridEventManager:
    """Manages SendGrid event webhook processing, validation, and storage."""
    
    VALID_EVENT_TYPES = {
        "processed", "delivered", "open", "click", "bounce", "dropped", 
        "spam_report", "unsubscribe", "group_resubscribe", "group_unsubscribe"
    }
    
    REQUIRED_FIELDS = {"email", "event", "timestamp"}
    
    def __init__(self, use_database: bool = True):
        """
        Initialize event manager with database or in-memory storage.
        
        Args:
            use_database: If True, use database storage; otherwise use in-memory
        """
        self._use_database = use_database
        if use_database:
            self._event_repository = EmailEventRepository()
        else:
            # Fallback to in-memory storage for development/testing
            self._events: List[Dict[str, Any]] = []
            self._max_events = 10000  # Prevent unbounded memory growth
    
    def process_events(self, events: List[Dict[str, Any]]) -> int:
        """
        Process and validate a batch of SendGrid webhook events.
        
        Args:
            events: List of event dictionaries from SendGrid webhook
            
        Returns:
            Number of successfully processed and stored events
        """
        processed_count = 0
        normalized_events = []
        
        for event in events:
            if self._validate_event(event):
                normalized_event = self._normalize_event(event)
                normalized_events.append(normalized_event)
                processed_count += 1
        
        # Store events using appropriate method
        if self._use_database and normalized_events:
            # Batch insert to database
            try:
                self._event_repository.create_events_batch(normalized_events)
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Failed to store events in database: {e}")
                # Fallback to in-memory if database fails
                for event in normalized_events:
                    self._store_event_in_memory(event)
                self._prune_events()
        elif not self._use_database:
            # Use in-memory storage
            for event in normalized_events:
                self._store_event_in_memory(event)
            self._prune_events()
        
        return processed_count
    
    def _validate_event(self, event: Dict[str, Any]) -> bool:
        """
        Validate a single SendGrid event.
        
        Args:
            event: Event dictionary to validate
            
        Returns:
            True if event is valid, False otherwise
        """
        if not isinstance(event, dict):
            return False
        
        # Check required fields
        if not self.REQUIRED_FIELDS.issubset(event.keys()):
            return False
        
        # Validate event type
        event_type = event.get("event")
        if event_type not in self.VALID_EVENT_TYPES:
            return False
        
        # Validate email format (basic check)
        email = event.get("email")
        if not email or "@" not in str(email):
            return False
        
        # Validate timestamp
        timestamp = event.get("timestamp")
        try:
            int(timestamp)
        except (ValueError, TypeError):
            return False
        
        return True
    
    def _normalize_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize event data for consistent storage.
        
        Args:
            event: Raw event dictionary
            
        Returns:
            Normalized event dictionary
        """
        normalized = {
            "event_type": event.get("event"),
            "email": event.get("email"),
            "timestamp": int(event.get("timestamp", 0)),
            "sg_event_id": event.get("sg_event_id"),
            "sg_message_id": event.get("sg_message_id"),
            "raw_data": event,
            "processed_at": int(time.time())
        }
        
        # Add optional fields if present
        if "url" in event:
            normalized["url"] = event["url"]
        if "user_agent" in event:
            normalized["user_agent"] = event["user_agent"]
        if "ip" in event:
            normalized["ip"] = event["ip"]
        if "response" in event:
            normalized["response"] = event["response"]
        if "reason" in event:
            normalized["reason"] = event["reason"]
        if "category" in event:
            normalized["category"] = event["category"]
        
        return normalized
    
    def _store_event_in_memory(self, event: Dict[str, Any]) -> None:
        """
        Store a normalized event in memory.
        
        Args:
            event: Normalized event dictionary
        """
        self._events.append(event)
    
    def _prune_events(self) -> None:
        """Remove oldest events if we exceed max storage limit."""
        if len(self._events) > self._max_events:
            # Remove oldest events (first in list)
            remove_count = len(self._events) - self._max_events
            self._events = self._events[remove_count:]
    
    def get_events(self, limit: int = 100, event_type: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Retrieve stored events with optional filtering.
        
        Args:
            limit: Maximum number of events to return
            event_type: Optional event type filter
            
        Returns:
            List of event dictionaries, most recent first
        """
        if self._use_database:
            try:
                return self._event_repository.get_events(limit=limit, event_type=event_type)
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Failed to get events from database: {e}")
                # Fallback to in-memory
                return self._get_events_in_memory(limit, event_type)
        else:
            return self._get_events_in_memory(limit, event_type)
    
    def _get_events_in_memory(self, limit: int, event_type: Optional[str]) -> List[Dict[str, Any]]:
        """Fallback in-memory event retrieval."""
        # Filter by event type if specified
        if event_type:
            filtered = [e for e in self._events if e.get("event_type") == event_type]
        else:
            filtered = self._events
        
        # Sort by timestamp descending (most recent first)
        sorted_events = sorted(filtered, key=lambda x: x["timestamp"], reverse=True)
        
        # Apply limit
        return sorted_events[:limit]
    
    def get_event_count(self) -> int:
        """Get total number of stored events."""
        if self._use_database:
            try:
                return self._event_repository.get_event_count()
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Failed to get event count from database: {e}")
                return len(self._events)
        else:
            return len(self._events)
    
    def get_events_by_email(self, email: str, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Retrieve events for a specific email address.
        
        Args:
            email: Email address to filter by
            limit: Maximum number of events to return
            
        Returns:
            List of event dictionaries for the email
        """
        if self._use_database:
            try:
                return self._event_repository.get_events_by_email(email, limit=limit)
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Failed to get events by email from database: {e}")
                return self._get_events_by_email_in_memory(email, limit)
        else:
            return self._get_events_by_email_in_memory(email, limit)
    
    def _get_events_by_email_in_memory(self, email: str, limit: int) -> List[Dict[str, Any]]:
        """Fallback in-memory email event retrieval."""
        filtered = [e for e in self._events if e.get("email") == email]
        sorted_events = sorted(filtered, key=lambda x: x["timestamp"], reverse=True)
        return sorted_events[:limit]
    
    def get_event_stats(self) -> Dict[str, Any]:
        """
        Get statistics about stored events.
        
        Returns:
            Dictionary with event statistics
        """
        if self._use_database:
            try:
                return self._event_repository.get_event_stats()
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Failed to get event stats from database: {e}")
                return self._get_event_stats_in_memory()
        else:
            return self._get_event_stats_in_memory()
    
    def _get_event_stats_in_memory(self) -> Dict[str, Any]:
        """Fallback in-memory event statistics."""
        stats = {
            "total_events": len(self._events),
            "by_type": {},
            "oldest_timestamp": None,
            "newest_timestamp": None
        }
        
        if not self._events:
            return stats
        
        # Count by event type
        for event in self._events:
            event_type = event.get("event_type", "unknown")
            stats["by_type"][event_type] = stats["by_type"].get(event_type, 0) + 1
        
        # Get timestamp range
        timestamps = [e["timestamp"] for e in self._events]
        stats["oldest_timestamp"] = min(timestamps)
        stats["newest_timestamp"] = max(timestamps)
        
        return stats
    
    def clear_events(self) -> int:
        """
        Clear all stored events.
        
        Returns:
            Number of events that were cleared
        """
        if self._use_database:
            try:
                return self._event_repository.clear_events()
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Failed to clear events from database: {e}")
                count = len(self._events)
                self._events.clear()
                return count
        else:
            count = len(self._events)
            self._events.clear()
            return count
    
    def clear_events_by_type(self, event_type: str) -> int:
        """
        Clear events of a specific type.
        
        Args:
            event_type: Type of events to clear
            
        Returns:
            Number of events that were cleared
        """
        if self._use_database:
            try:
                return self._event_repository.clear_events_by_type(event_type)
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Failed to clear events by type from database: {e}")
                original_count = len(self._events)
                self._events = [e for e in self._events if e.get("event_type") != event_type]
                return original_count - len(self._events)
        else:
            original_count = len(self._events)
            self._events = [e for e in self._events if e.get("event_type") != event_type]
            return original_count - len(self._events)