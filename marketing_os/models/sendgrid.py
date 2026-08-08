from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class SendGridEmailRequest(BaseModel):
    """Request model for sending emails via SendGrid."""
    to: str = Field(..., description="Recipient email address")
    from_email: str = Field(..., description="Sender email address (must be verified in SendGrid)")
    subject: str = Field(..., description="Email subject line")
    html: str = Field(..., description="HTML body of the email")
    text: Optional[str] = Field(None, description="Plain text body of the email")
    
    class Config:
        json_schema_extra = {
            "example": {
                "to": "recipient@example.com",
                "from_email": "sender@example.com",
                "subject": "Test Email from Marketing OS",
                "html": "<h1>Hello!</h1><p>This is a test email.</p>",
                "text": "Hello! This is a test email."
            }
        }


class SendGridEmailActivityRequest(BaseModel):
    """Request model for querying SendGrid email activity."""
    query: str = Field(..., description="SendGrid query string for email activity")
    limit: Optional[int] = Field(10, description="Maximum number of activity records to return")
    offset: Optional[int] = Field(0, description="Pagination offset for activity results")
    start_time: Optional[int] = Field(None, description="Filter activity after this Unix timestamp")
    end_time: Optional[int] = Field(None, description="Filter activity before this Unix timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": 'email="user@example.com"',
                "limit": 10,
                "offset": 0
            }
        }


class SendGridStatsRequest(BaseModel):
    """Request model for fetching SendGrid statistics."""
    start_date: str = Field(..., description="Start date (YYYY-MM-DD) for stats")
    end_date: Optional[str] = Field(None, description="End date (YYYY-MM-DD) for stats")
    aggregated_by: Optional[str] = Field("day", description="How to aggregate stats: day, week, or month")
    limit: Optional[int] = Field(10, description="Maximum number of statistics rows to return")
    
    class Config:
        json_schema_extra = {
            "example": {
                "start_date": "2026-01-01",
                "end_date": "2026-01-31",
                "aggregated_by": "day",
                "limit": 10
            }
        }


class SendGridSuppressionRequest(BaseModel):
    """Request model for fetching SendGrid suppression records."""
    suppression_type: str = Field(..., description="Suppression list to fetch: bounces, blocks, spam_reports, or unsubscribes")
    email: Optional[str] = Field(None, description="Filter suppression records by email address")
    start_time: Optional[int] = Field(None, description="Filter records after this Unix timestamp")
    end_time: Optional[int] = Field(None, description="Filter records before this Unix timestamp")
    limit: Optional[int] = Field(10, description="Maximum number of suppression records to return")
    
    class Config:
        json_schema_extra = {
            "example": {
                "suppression_type": "bounces",
                "email": "user@example.com",
                "limit": 10
            }
        }


class SendGridContactsRequest(BaseModel):
    """Request model for listing SendGrid marketing contacts."""
    query: Optional[str] = Field(None, description="Search query for contacts")
    page_size: Optional[int] = Field(100, description="Number of contacts to return per page")
    page_token: Optional[str] = Field(None, description="Pagination token for next page")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": 'email="user@example.com"',
                "page_size": 100
            }
        }


class SendGridEvent(BaseModel):
    """Model representing a SendGrid webhook event."""
    email: str = Field(..., description="Email address associated with the event")
    event: str = Field(..., description="Event type (processed, delivered, open, click, bounce, etc.)")
    timestamp: int = Field(..., description="Unix timestamp of the event")
    sg_event_id: Optional[str] = Field(None, description="SendGrid event ID")
    sg_message_id: Optional[str] = Field(None, description="SendGrid message ID")
    url: Optional[str] = Field(None, description="URL for click events")
    user_agent: Optional[str] = Field(None, description="User agent string")
    ip: Optional[str] = Field(None, description="IP address")
    response: Optional[str] = Field(None, description="Response message")
    reason: Optional[str] = Field(None, description="Reason for bounce/drop")
    category: Optional[str] = Field(None, description="Event category")
    
    class Config:
        json_schema_extra = {
            "example": {
                "email": "recipient@example.com",
                "event": "open",
                "timestamp": 1234567890,
                "sg_event_id": "abc123xyz",
                "sg_message_id": "msg123xyz"
            }
        }


class SendGridWebhookPayload(BaseModel):
    """Model representing a SendGrid webhook payload (array of events)."""
    events: List[SendGridEvent] = Field(..., description="Array of SendGrid events")
    
    class Config:
        json_schema_extra = {
            "example": {
                "events": [
                    {
                        "email": "recipient@example.com",
                        "event": "open",
                        "timestamp": 1234567890,
                        "sg_event_id": "abc123"
                    }
                ]
            }
        }


class SendGridEventResponse(BaseModel):
    """Response model for SendGrid event operations."""
    status: str = Field(..., description="Operation status")
    count: int = Field(..., description="Number of events returned/processed")
    events: Optional[List[Dict[str, Any]]] = Field(None, description="Event data")
    email: Optional[str] = Field(None, description="Email address (for email-specific queries)")
    message: Optional[str] = Field(None, description="Additional message")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "success",
                "count": 5,
                "events": [
                    {
                        "event_type": "open",
                        "email": "user@example.com",
                        "timestamp": 1234567890
                    }
                ]
            }
        }


class SendGridEventStats(BaseModel):
    """Model for SendGrid event statistics."""
    total_events: int = Field(..., description="Total number of stored events")
    by_type: Dict[str, int] = Field(..., description="Event counts by type")
    oldest_timestamp: Optional[int] = Field(None, description="Oldest event timestamp")
    newest_timestamp: Optional[int] = Field(None, description="Newest event timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "total_events": 150,
                "by_type": {
                    "open": 80,
                    "click": 50,
                    "bounce": 20
                },
                "oldest_timestamp": 1234567890,
                "newest_timestamp": 1234567900
            }
        }


class SendGridStatsResponse(BaseModel):
    """Response model for SendGrid statistics."""
    status: str = Field(..., description="Operation status")
    stats: SendGridEventStats
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "success",
                "stats": {
                    "total_events": 150,
                    "by_type": {
                        "open": 80,
                        "click": 50,
                        "bounce": 20
                    }
                }
            }
        }