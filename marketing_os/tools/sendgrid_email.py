import os
from typing import Any, Dict, Optional

import requests

SENDGRID_BASE_URL = "https://api.sendgrid.com/v3"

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

SENDGRID_GET_EMAIL_ACTIVITY_SPEC = {
    "name": "sendgrid_get_email_activity",
    "description": "Lookup SendGrid email activity records by query.",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "SendGrid query string for email activity."},
            "limit": {"type": "number", "description": "Maximum number of activity records to return."},
            "offset": {"type": "number", "description": "Pagination offset for activity results."},
            "start_time": {"type": "number", "description": "Filter activity after this Unix timestamp."},
            "end_time": {"type": "number", "description": "Filter activity before this Unix timestamp."}
        },
        "required": ["query"]
    }
}

SENDGRID_GET_STATS_SPEC = {
    "name": "sendgrid_get_stats",
    "description": "Fetch aggregate SendGrid statistics.",
    "input_schema": {
        "type": "object",
        "properties": {
            "start_date": {"type": "string", "description": "Start date (YYYY-MM-DD) for stats."},
            "end_date": {"type": "string", "description": "End date (YYYY-MM-DD) for stats."},
            "aggregated_by": {"type": "string", "enum": ["day", "week", "month"], "description": "How to aggregate stats."},
            "limit": {"type": "number", "description": "Maximum number of statistics rows to return."}
        },
        "required": ["start_date"]
    }
}

SENDGRID_GET_SUPPRESSIONS_SPEC = {
    "name": "sendgrid_get_suppressions",
    "description": "Fetch SendGrid suppression records (bounces, blocks, spam reports, unsubscribes).",
    "input_schema": {
        "type": "object",
        "properties": {
            "suppressionType": {
                "type": "string",
                "enum": ["bounces", "blocks", "spam_reports", "unsubscribes"],
                "description": "Suppression list to fetch."
            },
            "email": {"type": "string", "description": "Filter suppression records by email address."},
            "start_time": {"type": "number", "description": "Filter records after this Unix timestamp."},
            "end_time": {"type": "number", "description": "Filter records before this Unix timestamp."},
            "limit": {"type": "number", "description": "Maximum number of suppression records to return."}
        },
        "required": ["suppressionType"]
    }
}

SENDGRID_LIST_CONTACTS_SPEC = {
    "name": "sendgrid_list_contacts",
    "description": "List SendGrid marketing contacts.",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search query for contacts."},
            "page_size": {"type": "number", "description": "Number of contacts to return per page."},
            "page_token": {"type": "string", "description": "Pagination token for next page."}
        }
    }
}

SUPPRESSION_PATHS = {
    "bounces": "/suppression/bounces",
    "blocks": "/suppression/blocks",
    "spam_reports": "/suppression/spam_reports",
    "unsubscribes": "/suppression/unsubscribes",
}


def _get_sendgrid_api_key() -> str:
    api_key = os.getenv("SENDGRID_API_KEY")
    if not api_key:
        raise ValueError("SENDGRID_API_KEY not set")
    return api_key


def _build_sendgrid_error_response(error: Exception, response: Optional[requests.Response] = None) -> Dict[str, Any]:
    payload: Dict[str, Any] = {"status": "error", "message": str(error)}
    if response is not None:
        payload["code"] = response.status_code
        payload["sendgrid_response"] = response.text
    return payload


def _sendgrid_request(method: str, path: str, params: Optional[Dict[str, Any]] = None,
                      json_payload: Optional[Dict[str, Any]] = None,
                      data: Optional[Dict[str, Any]] = None) -> Any:
    api_key = _get_sendgrid_api_key()
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    try:
        response = requests.request(
            method,
            f"{SENDGRID_BASE_URL}{path}",
            params=params,
            json=json_payload,
            data=data,
            headers=headers,
            timeout=30,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        response = getattr(exc, "response", None)
        raise RuntimeError(_build_sendgrid_error_response(exc, response)) from exc

    content_type = response.headers.get("Content-Type", "")
    if "application/json" in content_type:
        return response.json()
    if response.text:
        return {"status": "success", "message": response.text}
    return {}


def sendgrid_send_email(args: Dict[str, Any]) -> Dict[str, Any]:
    try:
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

        _sendgrid_request("POST", "/mail/send", json_payload=payload)
        return {"status": "success", "message": "Email sent"}
    except Exception as exc:
        if isinstance(exc, RuntimeError) and isinstance(exc.__cause__, requests.RequestException):
            return exc.args[0] if isinstance(exc.args[0], dict) else {"status": "error", "message": str(exc)}
        return {"status": "error", "message": str(exc)}


def sendgrid_get_email_activity(args: Dict[str, Any]) -> Any:
    try:
        params: Dict[str, Any] = {"query": args["query"]}
        if args.get("limit") is not None:
            params["limit"] = args["limit"]
        if args.get("offset") is not None:
            params["offset"] = args["offset"]
        if args.get("start_time") is not None:
            params["start_time"] = args["start_time"]
        if args.get("end_time") is not None:
            params["end_time"] = args["end_time"]
        return _sendgrid_request("GET", "/messages", params=params)
    except Exception as exc:
        if isinstance(exc, RuntimeError) and isinstance(exc.__cause__, requests.RequestException):
            return exc.args[0] if isinstance(exc.args[0], dict) else {"status": "error", "message": str(exc)}
        return {"status": "error", "message": str(exc)}


def sendgrid_get_stats(args: Dict[str, Any]) -> Any:
    try:
        params: Dict[str, Any] = {"start_date": args["start_date"]}
        if args.get("end_date") is not None:
            params["end_date"] = args["end_date"]
        if args.get("aggregated_by") is not None:
            params["aggregated_by"] = args["aggregated_by"]
        if args.get("limit") is not None:
            params["limit"] = args["limit"]
        return _sendgrid_request("GET", "/stats", params=params)
    except Exception as exc:
        if isinstance(exc, RuntimeError) and isinstance(exc.__cause__, requests.RequestException):
            return exc.args[0] if isinstance(exc.args[0], dict) else {"status": "error", "message": str(exc)}
        return {"status": "error", "message": str(exc)}


def sendgrid_get_suppressions(args: Dict[str, Any]) -> Any:
    try:
        suppression_type = args["suppressionType"]
        path = SUPPRESSION_PATHS[suppression_type]
        params: Dict[str, Any] = {}
        if args.get("email") is not None:
            params["email"] = args["email"]
        if args.get("start_time") is not None:
            params["start_time"] = args["start_time"]
        if args.get("end_time") is not None:
            params["end_time"] = args["end_time"]
        if args.get("limit") is not None:
            params["limit"] = args["limit"]
        return _sendgrid_request("GET", path, params=params)
    except Exception as exc:
        if isinstance(exc, RuntimeError) and isinstance(exc.__cause__, requests.RequestException):
            return exc.args[0] if isinstance(exc.args[0], dict) else {"status": "error", "message": str(exc)}
        return {"status": "error", "message": str(exc)}


def sendgrid_list_contacts(args: Dict[str, Any]) -> Any:
    try:
        params: Dict[str, Any] = {}
        if args.get("query") is not None:
            params["query"] = args["query"]
        if args.get("page_size") is not None:
            params["page_size"] = args["page_size"]
        if args.get("page_token") is not None:
            params["page_token"] = args["page_token"]
        return _sendgrid_request("GET", "/marketing/contacts", params=params)
    except Exception as exc:
        if isinstance(exc, RuntimeError) and isinstance(exc.__cause__, requests.RequestException):
            return exc.args[0] if isinstance(exc.args[0], dict) else {"status": "error", "message": str(exc)}
        return {"status": "error", "message": str(exc)}


def register_sendgrid_tools(registry):
    registry.register_tool(
        name="sendgrid_send_email",
        spec=SENDGRID_SEND_EMAIL_SPEC,
        handler=sendgrid_send_email,
    )
    registry.register_tool(
        name="sendgrid_get_email_activity",
        spec=SENDGRID_GET_EMAIL_ACTIVITY_SPEC,
        handler=sendgrid_get_email_activity,
    )
    registry.register_tool(
        name="sendgrid_get_stats",
        spec=SENDGRID_GET_STATS_SPEC,
        handler=sendgrid_get_stats,
    )
    registry.register_tool(
        name="sendgrid_get_suppressions",
        spec=SENDGRID_GET_SUPPRESSIONS_SPEC,
        handler=sendgrid_get_suppressions,
    )
    registry.register_tool(
        name="sendgrid_list_contacts",
        spec=SENDGRID_LIST_CONTACTS_SPEC,
        handler=sendgrid_list_contacts,
    )
