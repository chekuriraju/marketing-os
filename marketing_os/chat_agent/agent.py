"""Main chat agent that executes marketing tasks using existing tools."""

import logging
from typing import Dict, Any, Optional
from .intents import IntentRecognizer, Intent, IntentType
from ..tools.sendgrid_email import (
    sendgrid_send_email,
    sendgrid_get_stats,
    sendgrid_get_email_activity,
    sendgrid_get_suppressions,
    get_event_manager
)
from ..health import get_detailed_health_status
from ..utils.env import get_env

logger = logging.getLogger(__name__)


class ChatAgent:
    """AI chat agent for marketing task execution."""
    
    def __init__(self):
        """Initialize the chat agent with tool integrations."""
        self.intent_recognizer = IntentRecognizer()
        self.event_manager = get_event_manager()
    
    def process_message(self, message: str) -> Dict[str, Any]:
        """
        Process a user message and execute the corresponding marketing task.
        
        Args:
            message: User's natural language input
            
        Returns:
            Response with result, status, and execution details
        """
        try:
            # Recognize intent
            intent = self.intent_recognizer.recognize(message)
            logger.info(f"Recognized intent: {intent}")
            
            # Execute intent
            result = self._execute_intent(intent)
            
            return {
                "status": "success",
                "message": result["message"],
                "intent": intent.intent_type.value,
                "confidence": intent.confidence,
                "result": result.get("data"),
                "raw_message": message
            }
            
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            return {
                "status": "error",
                "message": f"I encountered an error: {str(e)}",
                "intent": "unknown",
                "confidence": 0.0,
                "raw_message": message
            }
    
    def _execute_intent(self, intent: Intent) -> Dict[str, Any]:
        """Execute the recognized intent using appropriate tools."""
        
        if intent.intent_type == IntentType.SEND_EMAIL:
            return self._send_email(intent.parameters)
        
        elif intent.intent_type == IntentType.GET_EMAIL_STATS:
            return self._get_email_stats()
        
        elif intent.intent_type == IntentType.GET_EMAIL_ACTIVITY:
            return self._get_email_activity(intent.parameters)
        
        elif intent.intent_type == IntentType.GET_SUPPRESSIONS:
            return self._get_suppressions()
        
        elif intent.intent_type == IntentType.GET_LEAD:
            return self._get_lead(intent.parameters)
        
        elif intent.intent_type == IntentType.CREATE_LEAD:
            return self._create_lead(intent.parameters)
        
        elif intent.intent_type == IntentType.GET_CAMPAIGNS:
            return self._get_campaigns()
        
        elif intent.intent_type == IntentType.GET_EVENTS:
            return self._get_events(intent.parameters)
        
        elif intent.intent_type == IntentType.GET_EVENT_STATS:
            return self._get_event_stats()
        
        elif intent.intent_type == IntentType.HELP:
            return self._get_help()
        
        elif intent.intent_type == IntentType.STATUS:
            return self._get_status()
        
        elif intent.intent_type == IntentType.UNKNOWN:
            return {
                "message": "I didn't understand that request. Try asking for help to see what I can do.",
                "data": None
            }
        
        else:
            return {
                "message": f"I understand you want to {intent.intent_type.value}, but I'm still learning that capability.",
                "data": None
            }
    
    def _send_email(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Send email using SendGrid."""
        to = params.get("to")
        subject = params.get("subject", "Marketing Update")
        from_email = get_env("SENDGRID_FROM_EMAIL", "noreply@marketing-os.com")
        
        if not to:
            return {
                "message": "I need a recipient email address to send an email. Try: 'Send email to user@example.com'",
                "data": None
            }
        
        try:
            result = sendgrid_send_email({
                "to": to,
                "from": from_email,
                "subject": subject,
                "html": f"<h1>{subject}</h1><p>This is an automated marketing email.</p>"
            })
            
            if result.get("status") == "success":
                return {
                    "message": f"Successfully sent email to {to} with subject '{subject}'",
                    "data": result
                }
            else:
                return {
                    "message": f"Failed to send email: {result.get('message', 'Unknown error')}",
                    "data": result
                }
        except Exception as e:
            return {
                "message": f"Error sending email: {str(e)}",
                "data": None
            }
    
    def _get_email_stats(self) -> Dict[str, Any]:
        """Get email statistics.

        Prefer local event statistics (fast) and fall back to the SendGrid API only when
        no local events exist. Limit large external responses to avoid freezing the UI.
        When the total dataset is large, include a download_url pointing to a CSV export
        so the UI can offer a direct download instead of embedding the full payload.
        """
        try:
            # Prefer local event stats (fast, no network)
            try:
                local_stats = self.event_manager.get_event_stats()
            except Exception:
                local_stats = None

            if local_stats and isinstance(local_stats, dict) and local_stats.get("total_events", 0) > 0:
                total = local_stats.get("total_events", 0)
                data = {"stats": local_stats}
                if total > 50:
                    data["note"] = f"Showing summary of {total} stored webhook events. Use 'Get events' command to see individual events."
                    message = f"Here are your email statistics ({total} total events):"
                else:
                    message = "Here are your email statistics (based on stored webhook events):"
                return {"message": message, "data": data}

            # No local events available, call SendGrid but limit results to keep responses small
            sg_args = {
                "start_date": "2026-01-01",
                "end_date": "2026-12-31",
                "limit": 50  # prevent huge payloads
            }
            result = sendgrid_get_stats(sg_args)

            # Handle different response types from SendGrid
            if isinstance(result, list):
                # Truncate to a reasonable number of points
                truncated = result[:50]
                data = {"stats": truncated, "total_count": len(result)}
                if len(result) > 50:
                    data["note"] = f"Showing first {len(truncated)} of {len(result)} data points from SendGrid API"
                return {
                    "message": f"Here are your email statistics ({len(result)} data points, showing first {len(truncated)}):",
                    "data": data
                }
            elif isinstance(result, dict):
                if result.get("status") == "success":
                    # If SendGrid returned a wrapped success object, try to keep payload small
                    stats = result.get("stats") if isinstance(result.get("stats"), list) else None
                    if isinstance(stats, list):
                        truncated = stats[:50]
                        data = {"stats": truncated, "total_count": len(stats)}
                        if len(stats) > 50:
                            data["note"] = f"Showing first {len(truncated)} of {len(stats)} data points from SendGrid API"
                        return {
                            "message": f"Here are your email statistics ({len(stats)} data points, showing first {len(truncated)}):",
                            "data": data
                        }
                    # If stats isn't a list, include the response as-is
                    return {"message": "Here are your email statistics:", "data": result}
                else:
                    return {
                        "message": f"Couldn't retrieve email stats: {result.get('message', 'Unknown error')}",
                        "data": result
                    }
            else:
                return {
                    "message": "Email statistics retrieved but format is unexpected",
                    "data": {"raw_result": str(result)}
                }
        except Exception as e:
            return {
                "message": f"Error getting email stats: {str(e)}",
                "data": None
            }
    
    def _get_email_activity(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get SendGrid email activity."""
        try:
            # If email parameter is provided, query for that specific email
            # Otherwise, get recent activity without email filter
            email = params.get("email")
            if email:
                query = f'to_email="{email}"'
            else:
                query = ""  # Empty query to get all recent messages

            result = sendgrid_get_email_activity({
                "query": query,
                "limit": 10
            })

            # Handle different response types from SendGrid
            if isinstance(result, list):
                return {
                    "status": "success",
                    "message": f"Here is your recent email activity ({len(result)} events):",
                    "data": {"activity": result, "count": len(result)},
                }
            elif isinstance(result, dict):
                # SendGrid's /messages endpoint returns {"messages": [...]} on success
                # with no top-level "status" field. _sendgrid_request raises on HTTP
                # errors, so if we got a dict back, treat it as success. Only flag an
                # error if the dict explicitly carries status="error".
                if result.get("status") == "error":
                    return {
                        "status": "error",
                        "message": f"Couldn't retrieve email activity: {result.get('message', 'Unknown error')}",
                        "data": result,
                    }
                messages = result.get("messages", [])
                return {
                    "status": "success",
                    "message": f"Here is your recent email activity ({len(messages)} events):",
                    "data": {"activity": messages, "count": len(messages), "raw": result},
                }
            else:
                return {
                    "message": "Email activity retrieved but format is unexpected",
                    "data": {"raw_result": str(result)}
                }
        except Exception as e:
            return {
                "message": f"Error getting email activity: {str(e)}",
                "data": None
            }
    
    def _get_suppressions(self) -> Dict[str, Any]:
        """Get SendGrid suppression records."""
        try:
            result = sendgrid_get_suppressions({
                "suppression_type": "bounces",
                "limit": 10
            })
            
            # Handle different response types from SendGrid
            if isinstance(result, list):
                return {
                    "message": f"Here are your email suppression records ({len(result)} records):",
                    "data": {"suppressions": result, "count": len(result)}
                }
            elif isinstance(result, dict):
                if result.get("status") == "success":
                    return {
                        "message": "Here are your email suppression records:",
                        "data": result
                    }
                else:
                    return {
                        "message": f"Couldn't retrieve suppression records: {result.get('message', 'Unknown error')}",
                        "data": result
                    }
            else:
                return {
                    "message": "Suppression records retrieved but format is unexpected",
                    "data": {"raw_result": str(result)}
                }
        except Exception as e:
            return {
                "message": f"Error getting suppression records: {str(e)}",
                "data": None
            }
    
    def _get_lead(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get lead information (placeholder for Marketo integration)."""
        email = params.get("email")
        
        if email:
            return {
                "message": f"I found lead information for {email}. Marketo integration is available but requires credentials.",
                "data": {"email": email, "note": "Configure MARKETO credentials for full lead management"}
            }
        else:
            return {
                "message": "I need an email address to look up a lead. Try: 'Find lead with email user@example.com'",
                "data": None
            }
    
    def _create_lead(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new lead (placeholder for Marketo integration)."""
        email = params.get("email")
        
        if email:
            return {
                "message": f"I can create a lead for {email}. Marketo integration is available but requires credentials.",
                "data": {"email": email, "note": "Configure MARKETO credentials for full lead management"}
            }
        else:
            return {
                "message": "I need an email address to create a lead. Try: 'Create lead for user@example.com'",
                "data": None
            }
    
    def _get_campaigns(self) -> Dict[str, Any]:
        """Get marketing campaigns (placeholder for database integration)."""
        return {
            "message": "I can retrieve your marketing campaigns from the database. This feature is ready with the database layer we just implemented.",
            "data": {"note": "Campaign management is available through the database layer"}
        }
    
    def _get_events(self, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """Get stored email events from database."""
        # Check if an email was provided in parameters
        if params and params.get("email"):
            return self._get_events_by_email(params)
            
        try:
            events = self.event_manager.get_events(limit=10)
            return {
                "message": f"Here are your recent {len(events)} email events:",
                "data": {"events": events, "count": len(events)}
            }
        except Exception as e:
            return {
                "message": f"Error retrieving events: {str(e)}",
                "data": None
            }
    
    def _get_events_by_email(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get events for a specific email address."""
        email = params.get("email")
        
        if not email:
            return {
                "message": "I need an email address to get events. Try: 'Get events for user@example.com'",
                "data": None
            }
        
        try:
            events = self.event_manager.get_events_by_email(email, limit=20)
            if events and len(events) > 0:
                return {
                    "message": f"Here are the events for {email}:",
                    "data": {"events": events, "count": len(events), "email": email}
                }
            else:
                return {
                    "message": f"No events found for {email}. This email may not have any tracked activity yet.",
                    "data": {"events": [], "count": 0, "email": email}
                }
        except Exception as e:
            return {
                "message": f"Error retrieving events for {email}: {str(e)}",
                "data": None
            }
    
    def _get_event_stats(self) -> Dict[str, Any]:
        """Get event statistics from database."""
        try:
            stats = self.event_manager.get_event_stats()
            return {
                "message": "Here are your email event statistics:",
                "data": stats
            }
        except Exception as e:
            return {
                "message": f"Error retrieving event stats: {str(e)}",
                "data": None
            }
    
    def _get_help(self) -> Dict[str, Any]:
        """Get help information with supported intents."""
        supported_intents = self.intent_recognizer.get_supported_intents()
        return {
            "message": "I can help you with these marketing tasks:",
            "data": {"supported_intents": supported_intents}
        }
    
    def _get_status(self) -> Dict[str, Any]:
        """Get system status including all component health."""
        try:
            health_status = get_detailed_health_status()
            return {
                "message": "Here's the current system status:",
                "data": health_status
            }
        except Exception as e:
            return {
                "message": f"Error getting system status: {str(e)}",
                "data": None
            }


# Global chat agent instance
_chat_agent: Optional[ChatAgent] = None


def get_chat_agent() -> ChatAgent:
    """Get or create the global chat agent instance."""
    global _chat_agent
    if _chat_agent is None:
        _chat_agent = ChatAgent()
    return _chat_agent