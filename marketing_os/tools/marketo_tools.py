import os
from typing import Any, Dict, List, Optional

from ..core.marketo_client import MarketoApiClient, MarketoApiError, get_marketo_client_from_env

_MARKETO_CLIENT: Optional[MarketoApiClient] = None


def _get_marketo_client() -> MarketoApiClient:
    global _MARKETO_CLIENT
    if _MARKETO_CLIENT is None:
        _MARKETO_CLIENT = get_marketo_client_from_env()
    return _MARKETO_CLIENT


def _marketo_error_response(error: Exception) -> Dict[str, Any]:
    if isinstance(error, MarketoApiError):
        return {
            "status": "error",
            "message": str(error),
            "code": error.status_code,
            "response": error.response,
        }

    return {"status": "error", "message": str(error)}


def _build_json_schema(properties: Dict[str, Any], required: Optional[List[str]] = None) -> Dict[str, Any]:
    schema: Dict[str, Any] = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    return schema


def _register_marketo_tool(registry, name: str, description: str, input_schema: Dict[str, Any], handler):
    registry.register_tool(name=name, spec={"name": name, "description": description, "input_schema": input_schema}, handler=handler)


def _handle_marketo_get_forms(args: Dict[str, Any]) -> Any:
    try:
        client = _get_marketo_client()
        params: Dict[str, Any] = {}
        if args.get("maxReturn") is not None:
            params["maxReturn"] = args["maxReturn"]
        if args.get("offset") is not None:
            params["offset"] = args["offset"]
        if args.get("status") is not None:
            params["status"] = args["status"]
        return client.request("/asset/v1/forms.json", "GET", params=params)
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_get_form_by_id(args: Dict[str, Any]) -> Any:
    try:
        return _get_marketo_client().request(f"/asset/v1/form/{args['formId']}.json", "GET")
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_clone_form(args: Dict[str, Any]) -> Any:
    try:
        data: Dict[str, Any] = {
            "name": args["name"],
            "folder": f"{{\"id\": {args['folderId']}, \"type\": \"Folder\"}}",
        }
        if args.get("description") is not None:
            data["description"] = args["description"]
        return _get_marketo_client().request(
            f"/asset/v1/form/{args['formId']}/clone.json",
            "POST",
            data=data,
            content_type="application/x-www-form-urlencoded",
        )
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_approve_form(args: Dict[str, Any]) -> Any:
    try:
        return _get_marketo_client().request(
            f"/asset/v1/form/{args['formId']}/approve.json",
            "POST",
            data={"comment": args["comment"]} if args.get("comment") is not None else None,
        )
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_get_smart_lists(args: Dict[str, Any]) -> Any:
    try:
        params: Dict[str, Any] = {}
        if args.get("maxReturn") is not None:
            params["maxReturn"] = args["maxReturn"]
        if args.get("offset") is not None:
            params["offset"] = args["offset"]
        return _get_marketo_client().request("/asset/v1/smartLists.json", "GET", params=params)
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_get_smart_list_by_id(args: Dict[str, Any]) -> Any:
    try:
        return _get_marketo_client().request(f"/asset/v1/smartList/{args['smartListId']}.json", "GET")
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_get_channels(args: Dict[str, Any]) -> Any:
    try:
        params: Dict[str, Any] = {}
        if args.get("maxReturn") is not None:
            params["maxReturn"] = args["maxReturn"]
        if args.get("offset") is not None:
            params["offset"] = args["offset"]
        return _get_marketo_client().request("/asset/v1/channels.json", "GET", params=params)
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_get_channel_by_id(args: Dict[str, Any]) -> Any:
    try:
        return _get_marketo_client().request(f"/asset/v1/channel/{args['channelId']}.json", "GET")
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_create_channel(args: Dict[str, Any]) -> Any:
    try:
        data: Dict[str, Any] = {
            "name": args["name"],
            "type": args["type"],
        }
        if args.get("description") is not None:
            data["description"] = args["description"]
        if args.get("applicationId") is not None:
            data["applicationId"] = args["applicationId"]
        return _get_marketo_client().request("/asset/v1/channels.json", "POST", data=data)
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_update_channel(args: Dict[str, Any]) -> Any:
    try:
        data: Dict[str, Any] = {}
        if args.get("name") is not None:
            data["name"] = args["name"]
        if args.get("description") is not None:
            data["description"] = args["description"]
        if args.get("type") is not None:
            data["type"] = args["type"]
        if args.get("applicationId") is not None:
            data["applicationId"] = args["applicationId"]
        return _get_marketo_client().request(
            f"/asset/v1/channel/{args['channelId']}.json",
            "POST",
            data=data,
        )
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_delete_channel(args: Dict[str, Any]) -> Any:
    try:
        return _get_marketo_client().request(
            f"/asset/v1/channel/{args['channelId']}/delete.json",
            "POST",
        )
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_get_lead_by_id(args: Dict[str, Any]) -> Any:
    try:
        params: Dict[str, Any] = {}
        if args.get("fields") is not None:
            params["fields"] = ",".join(args["fields"])
        return _get_marketo_client().request(f"/rest/v1/lead/{args['leadId']}.json", "GET", params=params)
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_get_lead_by_email(args: Dict[str, Any]) -> Any:
    try:
        params: Dict[str, Any] = {
            "filterType": "email",
            "filterValues": args["email"],
        }
        if args.get("fields") is not None:
            params["fields"] = ",".join(args["fields"])
        return _get_marketo_client().request("/rest/v1/leads.json", "GET", params=params)
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_create_or_update_lead(args: Dict[str, Any]) -> Any:
    try:
        return _get_marketo_client().request(
            "/rest/v1/leads.json",
            "POST",
            data={
                "input": args["input"],
                "lookupField": args.get("lookupField", "email"),
                **({"partitionName": args["partitionName"]} if args.get("partitionName") is not None else {}),
            },
        )
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_delete_lead(args: Dict[str, Any]) -> Any:
    try:
        return _get_marketo_client().request(f"/rest/v1/leads/{args['leadId']}/delete.json", "POST")
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_get_lead_activities(args: Dict[str, Any]) -> Any:
    try:
        params: Dict[str, Any] = {"batchSize": str(args.get("batchSize", 100))}
        if args.get("activityTypeIds") is not None:
            params["activityTypeIds"] = ",".join(str(i) for i in args["activityTypeIds"])
        if args.get("nextPageToken") is not None:
            params["nextPageToken"] = args["nextPageToken"]
        return _get_marketo_client().request(
            f"/rest/v1/activities/lead/{args['leadId']}.json",
            "GET",
            params=params,
        )
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_get_lead_changes(args: Dict[str, Any]) -> Any:
    try:
        params: Dict[str, Any] = {"batchSize": str(args.get("batchSize", 100))}
        if args.get("fields") is not None:
            params["fields"] = ",".join(args["fields"])
        if args.get("nextPageToken") is not None:
            params["nextPageToken"] = args["nextPageToken"]
        return _get_marketo_client().request(
            f"/rest/v1/activities/lead/{args['leadId']}/changes.json",
            "GET",
            params=params,
        )
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_get_lead_lists(args: Dict[str, Any]) -> Any:
    try:
        params: Dict[str, Any] = {"batchSize": str(args.get("batchSize", 100))}
        if args.get("nextPageToken") is not None:
            params["nextPageToken"] = args["nextPageToken"]
        return _get_marketo_client().request(
            f"/rest/v1/lists/{args['leadId']}/leads.json",
            "GET",
            params=params,
        )
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_add_lead_to_list(args: Dict[str, Any]) -> Any:
    try:
        return _get_marketo_client().request(
            f"/rest/v1/lists/{args['listId']}/leads.json",
            "POST",
            data={"input": [{"id": lead_id} for lead_id in args["leadIds"]]},
        )
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_remove_lead_from_list(args: Dict[str, Any]) -> Any:
    try:
        return _get_marketo_client().request(
            f"/rest/v1/lists/{args['listId']}/leads/delete.json",
            "POST",
            data={"input": [{"id": lead_id} for lead_id in args["leadIds"]]},
        )
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_get_programs(args: Dict[str, Any]) -> Any:
    try:
        params: Dict[str, Any] = {
            "maxReturn": str(args.get("maxReturn", 200)),
            "offset": str(args.get("offset", 0)),
        }
        if args.get("filterType") is not None:
            params["filterType"] = args["filterType"]
        if args.get("filterValues") is not None:
            params["filterValues"] = args["filterValues"]
        if args.get("earliestUpdatedAt") is not None:
            params["earliestUpdatedAt"] = args["earliestUpdatedAt"]
        if args.get("latestUpdatedAt") is not None:
            params["latestUpdatedAt"] = args["latestUpdatedAt"]
        return _get_marketo_client().request("/asset/v1/programs.json", "GET", params=params)
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_get_program_by_id(args: Dict[str, Any]) -> Any:
    try:
        return _get_marketo_client().request(f"/asset/v1/program/{args['programId']}.json", "GET")
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_clone_program(args: Dict[str, Any]) -> Any:
    try:
        data = {
            "name": args["name"],
            "folder": f"{{\"id\": {args['folderId']}, \"type\": \"Folder\"}}",
        }
        if args.get("description") is not None:
            data["description"] = args["description"]
        return _get_marketo_client().request(
            f"/asset/v1/program/{args['programId']}/clone.json",
            "POST",
            data=data,
            content_type="application/x-www-form-urlencoded",
        )
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_get_program_members(args: Dict[str, Any]) -> Any:
    try:
        params = {"batchSize": str(args.get("batchSize", 200))}
        if args.get("fields") is not None:
            params["fields"] = ",".join(args["fields"])
        if args.get("nextPageToken") is not None:
            params["nextPageToken"] = args["nextPageToken"]
        return _get_marketo_client().request(
            f"/rest/v1/leads/programs/{args['programId']}.json",
            "GET",
            params=params,
        )
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_get_emails(args: Dict[str, Any]) -> Any:
    try:
        params: Dict[str, Any] = {}
        if args.get("maxReturn") is not None:
            params["maxReturn"] = args["maxReturn"]
        if args.get("offset") is not None:
            params["offset"] = args["offset"]
        if args.get("status") is not None:
            params["status"] = args["status"]
        return _get_marketo_client().request("/asset/v1/emails.json", "GET", params=params)
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_get_email_by_id(args: Dict[str, Any]) -> Any:
    try:
        return _get_marketo_client().request(f"/asset/v1/email/{args['emailId']}.json", "GET")
    except Exception as exc:
        return _marketo_error_response(exc)


def _handle_marketo_send_sample_email(args: Dict[str, Any]) -> Any:
    try:
        data: Dict[str, Any] = {"emailAddress": args["emailAddress"]}
        if args.get("textOnly") is not None:
            data["textOnly"] = str(args["textOnly"]).lower()
        if args.get("leadId") is not None:
            data["leadId"] = str(args["leadId"])
        return _get_marketo_client().request(
            f"/asset/v1/email/{args['emailId']}/sendSample.json",
            "POST",
            data=data,
            content_type="application/x-www-form-urlencoded",
        )
    except Exception as exc:
        return _marketo_error_response(exc)


def register_marketo_tools(registry):
    _register_marketo_tool(
        registry,
        "marketo_get_forms",
        "List forms in the Marketo instance. Filter by approval status and paginate with maxReturn/offset.",
        _build_json_schema(
            {
                "maxReturn": {"type": "number", "description": "Maximum forms to return", "example": 50},
                "offset": {"type": "number", "description": "Result pagination offset", "example": 0},
                "status": {"type": "string", "enum": ["approved", "draft"], "description": "Form approval status filter", "example": "approved"},
            }
        ),
        _handle_marketo_get_forms,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_form_by_id",
        "Retrieve a single form by numeric ID.",
        _build_json_schema(
            {"formId": {"type": "number", "description": "Form numeric ID", "example": 1234}}, 
            ["formId"]
        ),
        _handle_marketo_get_form_by_id,
    )
    _register_marketo_tool(
        registry,
        "marketo_clone_form",
        "Clone an existing Marketo form into a destination folder.",
        _build_json_schema(
            {
                "formId": {"type": "number", "description": "Source form ID to clone", "example": 1234},
                "name": {"type": "string", "description": "Name for the cloned form", "example": "Cloned Form Name"},
                "description": {"type": "string", "description": "Description for the cloned form", "example": "Description of cloned form"},
                "folderId": {"type": "number", "description": "Destination folder ID", "example": 567},
            },
            ["formId", "name", "folderId"],
        ),
        _handle_marketo_clone_form,
    )
    _register_marketo_tool(
        registry,
        "marketo_approve_form",
        "Approve a draft Marketo form.",
        _build_json_schema(
            {
                "formId": {"type": "number", "description": "Form ID to approve", "example": 1234},
                "comment": {"type": "string", "description": "Approval comment", "example": "Approved for production use"},
            },
            ["formId"],
        ),
        _handle_marketo_approve_form,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_smart_lists",
        "List Marketo smart lists with pagination support.",
        _build_json_schema(
            {
                "maxReturn": {"type": "number", "description": "Maximum smart lists to return", "example": 50},
                "offset": {"type": "number", "description": "Pagination offset", "example": 0},
            }
        ),
        _handle_marketo_get_smart_lists,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_smart_list_by_id",
        "Retrieve a single smart list by numeric ID.",
        _build_json_schema(
            {"smartListId": {"type": "number", "description": "Smart list numeric ID", "example": 1234}}, 
            ["smartListId"]
        ),
        _handle_marketo_get_smart_list_by_id,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_channels",
        "List Marketo channels with pagination support.",
        _build_json_schema(
            {
                "maxReturn": {"type": "number", "description": "Maximum channels to return", "example": 50},
                "offset": {"type": "number", "description": "Pagination offset", "example": 0},
            }
        ),
        _handle_marketo_get_channels,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_channel_by_id",
        "Retrieve a Marketo channel by numeric ID.",
        _build_json_schema(
            {"channelId": {"type": "number", "description": "Channel numeric ID", "example": 1234}}, 
            ["channelId"]
        ),
        _handle_marketo_get_channel_by_id,
    )
    _register_marketo_tool(
        registry,
        "marketo_create_channel",
        "Create a new Marketo channel for organizing marketing activities.",
        _build_json_schema(
            {
                "name": {"type": "string", "description": "Channel name", "example": "Email"},
                "description": {"type": "string", "description": "Channel description", "example": "Email marketing channel"},
                "type": {"type": "string", "description": "Channel type", "example": "Email"},
                "applicationId": {"type": "number", "description": "Application ID", "example": 1001},
            },
            ["name", "type"],
        ),
        _handle_marketo_create_channel,
    )
    _register_marketo_tool(
        registry,
        "marketo_update_channel",
        "Update an existing Marketo channel.",
        _build_json_schema(
            {
                "channelId": {"type": "number", "description": "Channel ID to update", "example": 1234},
                "name": {"type": "string", "description": "Updated channel name", "example": "Updated Email"},
                "description": {"type": "string", "description": "Updated channel description", "example": "Updated description"},
                "type": {"type": "string", "description": "Updated channel type", "example": "Email"},
                "applicationId": {"type": "number", "description": "Updated application ID", "example": 1001},
            },
            ["channelId"],
        ),
        _handle_marketo_update_channel,
    )
    _register_marketo_tool(
        registry,
        "marketo_delete_channel",
        "Delete a Marketo channel by ID. Use with caution - this cannot be undone.",
        _build_json_schema(
            {"channelId": {"type": "number", "description": "Channel ID to delete", "example": 1234}}, 
            ["channelId"]
        ),
        _handle_marketo_delete_channel,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_lead_by_id",
        "Retrieve a Marketo lead by its numeric ID with optional field selection.",
        _build_json_schema(
            {
                "leadId": {"type": "number", "description": "Lead numeric ID", "example": 1234},
                "fields": {"type": "array", "items": {"type": "string"}, "description": "List of field names to retrieve", "example": ["firstName", "lastName", "email", "company"]},
            },
            ["leadId"],
        ),
        _handle_marketo_get_lead_by_id,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_lead_by_email",
        "Look up a Marketo lead by email address with optional field selection.",
        _build_json_schema(
            {
                "email": {"type": "string", "format": "email", "description": "Lead email address", "example": "lead@example.com"},
                "fields": {"type": "array", "items": {"type": "string"}, "description": "List of field names to retrieve", "example": ["firstName", "lastName", "company"]},
            },
            ["email"],
        ),
        _handle_marketo_get_lead_by_email,
    )
    _register_marketo_tool(
        registry,
        "marketo_create_or_update_lead",
        "Bulk create or update Marketo leads. Supports deduplication and partition assignment.",
        _build_json_schema(
            {
                "input": {
                    "type": "array",
                    "description": "Array of lead data to create/update",
                    "items": {
                        "type": "object",
                        "properties": {
                            "email": {"type": "string", "format": "email", "example": "newlead@example.com"},
                            "firstName": {"type": "string", "example": "John"},
                            "lastName": {"type": "string", "example": "Doe"},
                            "company": {"type": "string", "example": "Acme Corp"},
                            "title": {"type": "string", "example": "Marketing Manager"},
                            "phone": {"type": "string", "example": "+1-555-0123"},
                            "address": {"type": "string"},
                            "city": {"type": "string", "example": "San Francisco"},
                            "state": {"type": "string", "example": "CA"},
                            "zipCode": {"type": "string", "example": "94102"},
                            "country": {"type": "string", "example": "USA"},
                            "website": {"type": "string", "example": "https://example.com"},
                            "customFields": {"type": "object"},
                        },
                    },
                },
                "lookupField": {"type": "string", "description": "Field to use for deduplication", "example": "email"},
                "partitionName": {"type": "string", "description": "Marketo partition name", "example": "Default Partition"},
            },
            ["input"],
        ),
        _handle_marketo_create_or_update_lead,
    )
    _register_marketo_tool(
        registry,
        "marketo_delete_lead",
        "Permanently delete a Marketo lead by ID. Use with caution - this cannot be undone.",
        _build_json_schema(
            {"leadId": {"type": "number", "description": "Lead ID to delete", "example": 1234}}, 
            ["leadId"]
        ),
        _handle_marketo_delete_lead,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_lead_activities",
        "Fetch activities for a Marketo lead with pagination support.",
        _build_json_schema(
            {
                "leadId": {"type": "number", "description": "Lead ID to query activities for", "example": 1234},
                "activityTypeIds": {"type": "array", "items": {"type": "number"}, "description": "Activity type IDs to filter", "example": [1, 2, 3]},
                "nextPageToken": {"type": "string", "description": "Pagination token", "example": "abc123"},
                "batchSize": {"type": "number", "description": "Batch size for pagination", "example": 100},
            },
            ["leadId"],
        ),
        _handle_marketo_get_lead_activities,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_lead_changes",
        "Fetch field-change history for a Marketo lead with pagination support.",
        _build_json_schema(
            {
                "leadId": {"type": "number", "description": "Lead ID to query changes for", "example": 1234},
                "fields": {"type": "array", "items": {"type": "string"}, "description": "Field names to track changes for", "example": ["firstName", "lastName", "email"]},
                "nextPageToken": {"type": "string", "description": "Pagination token", "example": "abc123"},
                "batchSize": {"type": "number", "description": "Batch size for pagination", "example": 100},
            },
            ["leadId"],
        ),
        _handle_marketo_get_lead_changes,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_lead_lists",
        "List static lists that a Marketo lead belongs to with pagination support.",
        _build_json_schema(
            {
                "leadId": {"type": "number", "description": "Lead ID to query lists for", "example": 1234},
                "batchSize": {"type": "number", "description": "Batch size for pagination", "example": 100},
                "nextPageToken": {"type": "string", "description": "Pagination token", "example": "abc123"},
            },
            ["leadId"],
        ),
        _handle_marketo_get_lead_lists,
    )
    _register_marketo_tool(
        registry,
        "marketo_add_lead_to_list",
        "Add leads to a static Marketo list in bulk.",
        _build_json_schema(
            {
                "listId": {"type": "number", "description": "List ID to add leads to", "example": 567},
                "leadIds": {"type": "array", "items": {"type": "number"}, "description": "Array of lead IDs to add", "example": [1234, 5678, 9012]},
            },
            ["listId", "leadIds"],
        ),
        _handle_marketo_add_lead_to_list,
    )
    _register_marketo_tool(
        registry,
        "marketo_remove_lead_from_list",
        "Remove leads from a static Marketo list in bulk.",
        _build_json_schema(
            {
                "listId": {"type": "number", "description": "List ID to remove leads from", "example": 567},
                "leadIds": {"type": "array", "items": {"type": "number"}, "description": "Array of lead IDs to remove", "example": [1234, 5678, 9012]},
            },
            ["listId", "leadIds"],
        ),
        _handle_marketo_remove_lead_from_list,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_programs",
        "List Marketo programs with filtering and pagination support.",
        _build_json_schema(
            {
                "maxReturn": {"type": "number", "description": "Maximum programs to return", "example": 200},
                "offset": {"type": "number", "description": "Pagination offset", "example": 0},
                "filterType": {"type": "string", "enum": ["id", "programType", "folder", "tag"], "description": "Filter type", "example": "programType"},
                "filterValues": {"type": "string", "description": "Filter values", "example": "Email"},
                "earliestUpdatedAt": {"type": "string", "description": "Earliest update timestamp filter", "example": "2026-01-01T00:00:00Z"},
                "latestUpdatedAt": {"type": "string", "description": "Latest update timestamp filter", "example": "2026-12-31T23:59:59Z"},
            }
        ),
        _handle_marketo_get_programs,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_program_by_id",
        "Retrieve a Marketo program by ID.",
        _build_json_schema(
            {"programId": {"type": "number", "description": "Program numeric ID", "example": 1234}}, 
            ["programId"]
        ),
        _handle_marketo_get_program_by_id,
    )
    _register_marketo_tool(
        registry,
        "marketo_clone_program",
        "Clone a Marketo program into a destination folder.",
        _build_json_schema(
            {
                "programId": {"type": "number", "description": "Source program ID to clone", "example": 1234},
                "name": {"type": "string", "description": "Name for the cloned program", "example": "Q2 Campaign Clone"},
                "folderId": {"type": "number", "description": "Destination folder ID", "example": 567},
                "description": {"type": "string", "description": "Description for the cloned program", "example": "Cloned program for Q2"},
            },
            ["programId", "name", "folderId"],
        ),
        _handle_marketo_clone_program,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_program_members",
        "List members of a Marketo program with field selection and pagination.",
        _build_json_schema(
            {
                "programId": {"type": "number", "description": "Program ID to query members for", "example": 1234},
                "fields": {"type": "array", "items": {"type": "string"}, "description": "Field names to retrieve", "example": ["firstName", "lastName", "email"]},
                "batchSize": {"type": "number", "description": "Batch size for pagination", "example": 200},
                "nextPageToken": {"type": "string", "description": "Pagination token", "example": "abc123"},
            },
            ["programId"],
        ),
        _handle_marketo_get_program_members,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_emails",
        "List Marketo email assets with filtering and pagination support.",
        _build_json_schema(
            {
                "maxReturn": {"type": "number", "description": "Maximum emails to return", "example": 50},
                "offset": {"type": "number", "description": "Pagination offset", "example": 0},
                "status": {"type": "string", "enum": ["approved", "draft"], "description": "Email status filter", "example": "approved"},
            }
        ),
        _handle_marketo_get_emails,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_email_by_id",
        "Retrieve a Marketo email asset by ID.",
        _build_json_schema(
            {"emailId": {"type": "number", "description": "Email numeric ID", "example": 1234}}, 
            ["emailId"]
        ),
        _handle_marketo_get_email_by_id,
    )
    _register_marketo_tool(
        registry,
        "marketo_send_sample_email",
        "Send a sample email from a Marketo email asset for testing.",
        _build_json_schema(
            {
                "emailId": {"type": "number", "description": "Email ID to send", "example": 1234},
                "emailAddress": {"type": "string", "format": "email", "description": "Recipient email address", "example": "test@example.com"},
                "textOnly": {"type": "boolean", "description": "Send text-only version", "example": False},
                "leadId": {"type": "number", "description": "Lead ID for personalization", "example": 5678},
            },
            ["emailId", "emailAddress"],
        ),
        _handle_marketo_send_sample_email,
    )
