"""Database repository for SendGrid event storage."""

from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc, func, and_
from .models import EmailEvent
from .connection import get_db_context


class EmailEventRepository:
    """Repository for managing email events in the database."""
    
    def __init__(self, db: Optional[Session] = None):
        """
        Initialize repository with optional database session.
        
        Args:
            db: Optional database session. If not provided, will create context manager.
        """
        self._db = db
        self._use_context = db is None
    
    def _get_db(self) -> Session:
        """Get database session, using context manager if needed."""
        if self._use_context:
            # This will be handled by context manager
            return None
        return self._db
    
    def create_event(self, event_data: Dict[str, Any]) -> EmailEvent:
        """
        Create a new email event in the database.
        
        Args:
            event_data: Dictionary containing event data
            
        Returns:
            Created EmailEvent instance
        """
        with get_db_context() as db:
            event = EmailEvent(
                email=event_data.get("email"),
                event_type=event_data.get("event_type"),
                timestamp=event_data.get("timestamp"),
                sg_event_id=event_data.get("sg_event_id"),
                sg_message_id=event_data.get("sg_message_id"),
                url=event_data.get("url"),
                user_agent=event_data.get("user_agent"),
                ip=event_data.get("ip"),
                response=event_data.get("response"),
                reason=event_data.get("reason"),
                category=event_data.get("category"),
                raw_data=event_data.get("raw_data"),
                lead_id=event_data.get("lead_id")
            )
            db.add(event)
            db.commit()
            db.refresh(event)
            return event
    
    def create_events_batch(self, events_data: List[Dict[str, Any]]) -> int:
        """
        Create multiple email events in a single transaction.
        
        Args:
            events_data: List of event data dictionaries
            
        Returns:
            Number of events created
        """
        with get_db_context() as db:
            events = [
                EmailEvent(
                    email=event.get("email"),
                    event_type=event.get("event_type"),
                    timestamp=event.get("timestamp"),
                    sg_event_id=event.get("sg_event_id"),
                    sg_message_id=event.get("sg_message_id"),
                    url=event.get("url"),
                    user_agent=event.get("user_agent"),
                    ip=event.get("ip"),
                    response=event.get("response"),
                    reason=event.get("reason"),
                    category=event.get("category"),
                    raw_data=event.get("raw_data"),
                    lead_id=event.get("lead_id")
                )
                for event in events_data
            ]
            db.add_all(events)
            db.commit()
            return len(events)
    
    def get_events(
        self, 
        limit: int = 100, 
        event_type: Optional[str] = None,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Retrieve events with optional filtering.
        
        Args:
            limit: Maximum number of events to return
            event_type: Optional event type filter
            offset: Pagination offset
            
        Returns:
            List of event dictionaries
        """
        with get_db_context() as db:
            query = db.query(EmailEvent)
            
            if event_type:
                query = query.filter(EmailEvent.event_type == event_type)
            
            events = query.order_by(desc(EmailEvent.timestamp)).offset(offset).limit(limit).all()
            
            return [self._event_to_dict(event) for event in events]
    
    def get_events_by_email(
        self, 
        email: str, 
        limit: int = 100,
        event_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve events for a specific email address.
        
        Args:
            email: Email address to filter by
            limit: Maximum number of events to return
            event_type: Optional event type filter
            
        Returns:
            List of event dictionaries for the email
        """
        with get_db_context() as db:
            query = db.query(EmailEvent).filter(EmailEvent.email == email)
            
            if event_type:
                query = query.filter(EmailEvent.event_type == event_type)
            
            events = query.order_by(desc(EmailEvent.timestamp)).limit(limit).all()
            
            return [self._event_to_dict(event) for event in events]
    
    def get_event_stats(self) -> Dict[str, Any]:
        """
        Get statistics about stored events.
        
        Returns:
            Dictionary with event statistics
        """
        with get_db_context() as db:
            total_count = db.query(func.count(EmailEvent.id)).scalar()
            
            # Count by event type
            type_counts = db.query(
                EmailEvent.event_type, 
                func.count(EmailEvent.id)
            ).group_by(EmailEvent.event_type).all()
            
            by_type = {event_type: count for event_type, count in type_counts}
            
            # Get timestamp range
            timestamp_range = db.query(
                func.min(EmailEvent.timestamp),
                func.max(EmailEvent.timestamp)
            ).first()
            
            oldest_timestamp = timestamp_range[0] if timestamp_range and timestamp_range[0] else None
            newest_timestamp = timestamp_range[1] if timestamp_range and timestamp_range[1] else None
            
            return {
                "total_events": total_count or 0,
                "by_type": by_type,
                "oldest_timestamp": oldest_timestamp,
                "newest_timestamp": newest_timestamp
            }
    
    def get_event_count(self) -> int:
        """Get total number of stored events."""
        with get_db_context() as db:
            return db.query(func.count(EmailEvent.id)).scalar() or 0
    
    def clear_events(self) -> int:
        """
        Clear all events from the database.
        
        Returns:
            Number of events that were cleared
        """
        with get_db_context() as db:
            count = db.query(func.count(EmailEvent.id)).scalar() or 0
            db.query(EmailEvent).delete()
            db.commit()
            return count
    
    def clear_events_by_type(self, event_type: str) -> int:
        """
        Clear events of a specific type.
        
        Args:
            event_type: Type of events to clear
            
        Returns:
            Number of events that were cleared
        """
        with get_db_context() as db:
            count = db.query(func.count(EmailEvent.id)).filter(
                EmailEvent.event_type == event_type
            ).scalar() or 0
            
            db.query(EmailEvent).filter(
                EmailEvent.event_type == event_type
            ).delete()
            
            db.commit()
            return count
    
    def _event_to_dict(self, event: EmailEvent) -> Dict[str, Any]:
        """
        Convert EmailEvent model to dictionary.
        
        Args:
            event: EmailEvent instance
            
        Returns:
            Dictionary representation of the event
        """
        return {
            "id": event.id,
            "event_type": event.event_type,
            "email": event.email,
            "timestamp": event.timestamp,
            "sg_event_id": event.sg_event_id,
            "sg_message_id": event.sg_message_id,
            "url": event.url,
            "user_agent": event.user_agent,
            "ip": event.ip,
            "response": event.response,
            "reason": event.reason,
            "category": event.category,
            "raw_data": event.raw_data,
            "processed_at": event.processed_at.isoformat() if event.processed_at else None,
            "lead_id": event.lead_id
        }