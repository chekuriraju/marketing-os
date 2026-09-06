"""Intent recognition system for marketing tasks."""

from enum import Enum
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
import re


class IntentType(Enum):
    """Types of marketing intents the chat agent can handle."""
    
    # SendGrid Intents
    SEND_EMAIL = "send_email"
    GET_EMAIL_STATS = "get_email_stats"
    GET_EMAIL_ACTIVITY = "get_email_activity"
    GET_SUPPRESSIONS = "get_suppressions"
    
    # Marketo Intents
    GET_LEAD = "get_lead"
    CREATE_LEAD = "create_lead"
    GET_CAMPAIGNS = "get_campaigns"
    TRIGGER_CAMPAIGN = "trigger_campaign"
    GET_LEAD_ACTIVITY = "get_lead_activity"
    
    # Database Intents
    GET_EVENTS = "get_events"
    GET_EVENT_STATS = "get_event_stats"
    GET_CAMPAIGN_PERFORMANCE = "get_campaign_performance"
    
    # General Intents
    HELP = "help"
    STATUS = "status"
    UNKNOWN = "unknown"


@dataclass
class Intent:
    """Represents a recognized intent with extracted parameters."""
    intent_type: IntentType
    confidence: float
    parameters: Dict[str, Any]
    raw_text: str
    
    def __repr__(self):
        return f"Intent(type={self.intent_type.value}, confidence={self.confidence}, params={self.parameters})"


class IntentRecognizer:
    """Recognizes marketing intents from natural language input."""
    
    def __init__(self):
        """Initialize the intent recognizer with patterns."""
        self.patterns = self._build_patterns()
    
    def _build_patterns(self) -> Dict[IntentType, List[Dict[str, Any]]]:
        """Build regex patterns for intent recognition."""
        return {
            IntentType.SEND_EMAIL: [
                {
                    "pattern": r"(send|email|mail).*to\s*([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})",
                    "params": ["to"],
                    "confidence": 0.95,
                    "param_mapping": {"to": 2}
                },
                {
                    "pattern": r"([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}).*(send|email|mail)",
                    "params": ["to"],
                    "confidence": 0.9,
                    "param_mapping": {"to": 1}
                },
                {
                    "pattern": r"(send|email|mail).*subject\s*[\"']?([^\"']+)[\"']?",
                    "params": ["subject"],
                    "confidence": 0.8,
                    "param_mapping": {"subject": 2}
                }
            ],
            IntentType.GET_EMAIL_STATS: [
                {
                    "pattern": r"(get|show|fetch).*email.*stat",
                    "params": [],
                    "confidence": 0.9
                },
                {
                    "pattern": r"(email|sendgrid).*stat",
                    "params": [],
                    "confidence": 0.8
                }
            ],
            IntentType.GET_EMAIL_ACTIVITY: [
                {
                    "pattern": r"(get|show|fetch).*email.*activ.*for\s*([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})",
                    "params": ["email"],
                    "confidence": 0.95,
                    "param_mapping": {"email": 2}
                },
                {
                    "pattern": r"([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}).*email.*activ",
                    "params": ["email"],
                    "confidence": 0.9,
                    "param_mapping": {"email": 1}
                },
                {
                    "pattern": r"(get|show|fetch).*email.*activ",
                    "params": [],
                    "confidence": 0.9
                },
                {
                    "pattern": r"(email|sendgrid).*activ",
                    "params": [],
                    "confidence": 0.8
                }
            ],
            IntentType.GET_LEAD: [
                {
                    "pattern": r"(get|find|show).*lead.*for\s*([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})",
                    "params": ["email"],
                    "confidence": 0.95,
                    "param_mapping": {"email": 2}
                },
                {
                    "pattern": r"(get|find|show).*lead.*with\s+email\s*([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})",
                    "params": ["email"],
                    "confidence": 0.95,
                    "param_mapping": {"email": 2}
                },
                {
                    "pattern": r"(get|find|show).*lead.*with\s*([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})",
                    "params": ["email"],
                    "confidence": 0.95,
                    "param_mapping": {"email": 2}
                },
                {
                    "pattern": r"([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}).*lead",
                    "params": ["email"],
                    "confidence": 0.9,
                    "param_mapping": {"email": 1}
                },
                {
                    "pattern": r"(get|find|show).*lead",
                    "params": [],
                    "confidence": 0.7
                }
            ],
            IntentType.CREATE_LEAD: [
                {
                    "pattern": r"(create|add|new).*lead.*for\s*([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})",
                    "params": ["email"],
                    "confidence": 0.95,
                    "param_mapping": {"email": 2}  # Map 'email' to group 2
                },
                {
                    "pattern": r"(create|add|new).*lead",
                    "params": [],
                    "confidence": 0.9
                }
            ],
            IntentType.GET_CAMPAIGNS: [
                {
                    "pattern": r"(get|show|list).*campaign",
                    "params": [],
                    "confidence": 0.9
                }
            ],
            IntentType.GET_EVENT_STATS: [
                {
                    "pattern": r"(get|show).*event.*stat",
                    "params": [],
                    "confidence": 0.95
                },
                {
                    "pattern": r"event.*stat",
                    "params": [],
                    "confidence": 0.9
                }
            ],
            IntentType.GET_EVENTS: [
                {
                    "pattern": r"(get|show|fetch).*event.*for\s*([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})",
                    "params": ["email"],
                    "confidence": 0.95,
                    "param_mapping": {"email": 2}
                },
                {
                    "pattern": r"(get|show|fetch).*event.*with\s+email\s*([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})",
                    "params": ["email"],
                    "confidence": 0.95,
                    "param_mapping": {"email": 2}
                },
                {
                    "pattern": r"([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}).*event",
                    "params": ["email"],
                    "confidence": 0.9,
                    "param_mapping": {"email": 1}
                },
                {
                    "pattern": r"(get|show|fetch).*event",
                    "params": [],
                    "confidence": 0.7
                },
                {
                    "pattern": r"(event|webhook).*data",
                    "params": [],
                    "confidence": 0.6
                }
            ],
            IntentType.HELP: [
                {
                    "pattern": r"(help|what.*can.*you.*do|capabilities)",
                    "params": [],
                    "confidence": 0.9
                }
            ],
            IntentType.STATUS: [
                {
                    "pattern": r"(status|health|how.*are.*you)",
                    "params": [],
                    "confidence": 0.9
                }
            ]
        }
    
    def recognize(self, text: str) -> Intent:
        """
        Recognize intent from natural language text.
        
        Args:
            text: User input text
            
        Returns:
            Recognized intent with parameters
        """
        text_lower = text.lower().strip()
        
        # Check each intent type
        for intent_type, patterns in self.patterns.items():
            for pattern_info in patterns:
                match = re.search(pattern_info["pattern"], text_lower, re.IGNORECASE)
                if match:
                    params = {}
                    # Extract parameters
                    param_mapping = pattern_info.get("param_mapping", {})
                    for i, param_name in enumerate(pattern_info["params"]):
                        # Use param_mapping if available, otherwise use sequential group numbers
                        group_num = param_mapping.get(param_name, i + 1)
                        if group_num <= len(match.groups()):
                            params[param_name] = match.group(group_num).strip()
                    
                    # For email patterns, validate the extracted email
                    if "email" in params and not self._is_valid_email(params["email"]):
                        continue  # Skip invalid email patterns
                    
                    return Intent(
                        intent_type=intent_type,
                        confidence=pattern_info["confidence"],
                        parameters=params,
                        raw_text=text
                    )
        
        # No pattern matched
        return Intent(
            intent_type=IntentType.UNKNOWN,
            confidence=0.0,
            parameters={},
            raw_text=text
        )
    
    def _is_valid_email(self, email: str) -> bool:
        """Validate email format."""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    
    def get_supported_intents(self) -> List[str]:
        """Get list of supported intent descriptions."""
        return [
            "Send email: 'Send email to user@example.com with subject Welcome'",
            "Get email stats: 'Show email statistics' or 'Get SendGrid stats'",
            "Get email activity: 'Show email activity' or 'Show email activity for user@example.com'",
            "Get lead: 'Find lead for user@example.com' or 'Find lead with email user@example.com'",
            "Create lead: 'Create lead for user@example.com'",
            "Get campaigns: 'List all campaigns'",
            "Get events: 'Show email events' or 'Get events for user@example.com' or 'Get events with email user@example.com'",
            "Get event stats: 'Show event statistics'",
            "Help: 'What can you do?' or 'Help'",
            "Status: 'Status check' or 'How are you?'"
        ]