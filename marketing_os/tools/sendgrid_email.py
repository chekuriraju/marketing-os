import os
import requests
from typing import Dict, Any

SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY")

SENDGRID_SEND_EMAIL_SPEC = {
    "name": "sendgrid_send_email",
    "description": "Send an email via SendGrid",
    "input_schema": {
        "type": "object",
        "properties": {
            "to": {"type": "string", "description": "Recipient email address"},
            "from": {"type": "string", "description": "Sender email address (verified in SendGrid)"},
            "subject": {"type": "string", "description": "Email subject line"},
            "html": {"type": "string", "description": "HTML body of the email"},
            "text": {"type": "string", "description": "Plain text body of the email"}
        },
        "required": ["to", "from", "subject", "html"]
    }
}

def sendgrid_send_email(args: Dict[str, Any]) -> Dict[str, Any]:
    if not SENDGRID_API_KEY:
        return {"status": "error", "message": "SENDGRID_API_KEY not set"}

    url = "https://api.sendgrid.com/v3/mail/send"

    payload: Dict[str, Any] = {
        "personalizations": [
            {"to": [{"email": args["to"]}]}
        ],
        "from": {"email": args["from"]},
        "subject": args["subject"],
        "content": [
            {"type": "text/html", "value": args["html"]}
        ]
    }

    text_body = args.get("text")
    if text_body:
        payload["content"].append({"type": "text/plain", "value": text_body})

    headers = {
        "Authorization": f"Bearer {SENDGRID_API_KEY}",
        "Content-Type": "application/json"
    }

    r = requests.post(url, json=payload, headers=headers)

    if r.status_code in [200, 202]:
        return {"status": "success", "message": "Email sent"}
    else:
        return {
            "status": "error",
            "code": r.status_code,
            "sendgrid_response": r.text
        }

def register_sendgrid_tools(registry):
    registry.register_tool(
        name="sendgrid_send_email",
        spec=SENDGRID_SEND_EMAIL_SPEC,
        handler=sendgrid_send_email
    )
