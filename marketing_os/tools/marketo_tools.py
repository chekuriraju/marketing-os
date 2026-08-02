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
                "maxReturn": {"type": "number", "description": "Maximum forms to return."},
                "offset": {"type": "number", "description": "Result pagination offset."},
                "status": {"type": "string", "enum": ["approved", "draft"], "description": "Form approval status filter."},
            }
        ),
        _handle_marketo_get_forms,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_form_by_id",
        "Retrieve a single form by numeric ID.",
        _build_json_schema({"formId": {"type": "number"}}, ["formId"]),
        _handle_marketo_get_form_by_id,
    )
    _register_marketo_tool(
        registry,
        "marketo_clone_form",
        "Clone an existing Marketo form into a destination folder.",
        _build_json_schema(
            {
                "formId": {"type": "number"},
                "name": {"type": "string"},
                "description": {"type": "string"},
                "folderId": {"type": "number"},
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
                "formId": {"type": "number"},
                "comment": {"type": "string"},
            },
            ["formId"],
        ),
        _handle_marketo_approve_form,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_smart_lists",
        "List Marketo smart lists.",
        _build_json_schema(
            {
                "maxReturn": {"type": "number"},
                "offset": {"type": "number"},
            }
        ),
        _handle_marketo_get_smart_lists,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_smart_list_by_id",
        "Retrieve a single smart list by numeric ID.",
        _build_json_schema({"smartListId": {"type": "number"}}, ["smartListId"]),
        _handle_marketo_get_smart_list_by_id,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_channels",
        "List Marketo channels.",
        _build_json_schema(
            {
                "maxReturn": {"type": "number"},
                "offset": {"type": "number"},
            }
        ),
        _handle_marketo_get_channels,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_channel_by_id",
        "Retrieve a Marketo channel by numeric ID.",
        _build_json_schema({"channelId": {"type": "number"}}, ["channelId"]),
        _handle_marketo_get_channel_by_id,
    )
    _register_marketo_tool(
        registry,
        "marketo_create_channel",
        "Create a new Marketo channel.",
        _build_json_schema(
            {
                "name": {"type": "string"},
                "description": {"type": "string"},
                "type": {"type": "string"},
                "applicationId": {"type": "number"},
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
                "channelId": {"type": "number"},
                "name": {"type": "string"},
                "description": {"type": "string"},
                "type": {"type": "string"},
                "applicationId": {"type": "number"},
            },
            ["channelId"],
        ),
        _handle_marketo_update_channel,
    )
    _register_marketo_tool(
        registry,
        "marketo_delete_channel",
        "Delete a Marketo channel by ID.",
        _build_json_schema({"channelId": {"type": "number"}}, ["channelId"]),
        _handle_marketo_delete_channel,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_lead_by_id",
        "Retrieve a Marketo lead by its numeric ID.",
        _build_json_schema(
            {
                "leadId": {"type": "number"},
                "fields": {"type": "array", "items": {"type": "string"}},
            },
            ["leadId"],
        ),
        _handle_marketo_get_lead_by_id,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_lead_by_email",
        "Look up a Marketo lead by email address.",
        _build_json_schema(
            {
                "email": {"type": "string", "format": "email"},
                "fields": {"type": "array", "items": {"type": "string"}},
            },
            ["email"],
        ),
        _handle_marketo_get_lead_by_email,
    )
    _register_marketo_tool(
        registry,
        "marketo_create_or_update_lead",
        "Bulk create or update Marketo leads.",
        _build_json_schema(
            {
                "input": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "email": {"type": "string", "format": "email"},
                            "firstName": {"type": "string"},
                            "lastName": {"type": "string"},
                            "company": {"type": "string"},
                            "title": {"type": "string"},
                            "phone": {"type": "string"},
                            "address": {"type": "string"},
                            "city": {"type": "string"},
                            "state": {"type": "string"},
                            "zipCode": {"type": "string"},
                            "country": {"type": "string"},
                            "website": {"type": "string"},
                            "customFields": {"type": "object"},
                        },
                    },
                },
                "lookupField": {"type": "string", "enum": ["email", "id", "cookie"]},
                "partitionName": {"type": "string"},
            },
            ["input"],
        ),
        _handle_marketo_create_or_update_lead,
    )
    _register_marketo_tool(
        registry,
        "marketo_delete_lead",
        "Permanently delete a Marketo lead by ID.",
        _build_json_schema({"leadId": {"type": "number"}}, ["leadId"]),
        _handle_marketo_delete_lead,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_lead_activities",
        "Fetch activities for a Marketo lead.",
        _build_json_schema(
            {
                "leadId": {"type": "number"},
                "activityTypeIds": {"type": "array", "items": {"type": "number"}},
                "nextPageToken": {"type": "string"},
                "batchSize": {"type": "number"},
            },
            ["leadId"],
        ),
        _handle_marketo_get_lead_activities,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_lead_changes",
        "Fetch field-change history for a Marketo lead.",
        _build_json_schema(
            {
                "leadId": {"type": "number"},
                "fields": {"type": "array", "items": {"type": "string"}},
                "nextPageToken": {"type": "string"},
                "batchSize": {"type": "number"},
            },
            ["leadId"],
        ),
        _handle_marketo_get_lead_changes,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_lead_lists",
        "List static lists that a Marketo lead belongs to.",
        _build_json_schema(
            {
                "leadId": {"type": "number"},
                "batchSize": {"type": "number"},
                "nextPageToken": {"type": "string"},
            },
            ["leadId"],
        ),
        _handle_marketo_get_lead_lists,
    )
    _register_marketo_tool(
        registry,
        "marketo_add_lead_to_list",
        "Add leads to a static Marketo list.",
        _build_json_schema(
            {
                "listId": {"type": "number"},
                "leadIds": {"type": "array", "items": {"type": "number"}},
            },
            ["listId", "leadIds"],
        ),
        _handle_marketo_add_lead_to_list,
    )
    _register_marketo_tool(
        registry,
        "marketo_remove_lead_from_list",
        "Remove leads from a static Marketo list.",
        _build_json_schema(
            {
                "listId": {"type": "number"},
                "leadIds": {"type": "array", "items": {"type": "number"}},
            },
            ["listId", "leadIds"],
        ),
        _handle_marketo_remove_lead_from_list,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_programs",
        "List Marketo programs.",
        _build_json_schema(
            {
                "maxReturn": {"type": "number"},
                "offset": {"type": "number"},
                "filterType": {"type": "string", "enum": ["id", "programType", "folder", "tag"]},
                "filterValues": {"type": "string"},
                "earliestUpdatedAt": {"type": "string"},
                "latestUpdatedAt": {"type": "string"},
            }
        ),
        _handle_marketo_get_programs,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_program_by_id",
        "Retrieve a Marketo program by ID.",
        _build_json_schema({"programId": {"type": "number"}}, ["programId"]),
        _handle_marketo_get_program_by_id,
    )
    _register_marketo_tool(
        registry,
        "marketo_clone_program",
        "Clone a Marketo program into a folder.",
        _build_json_schema(
            {
                "programId": {"type": "number"},
                "name": {"type": "string"},
                "folderId": {"type": "number"},
                "description": {"type": "string"},
            },
            ["programId", "name", "folderId"],
        ),
        _handle_marketo_clone_program,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_program_members",
        "List members of a Marketo program.",
        _build_json_schema(
            {
                "programId": {"type": "number"},
                "fields": {"type": "array", "items": {"type": "string"}},
                "batchSize": {"type": "number"},
                "nextPageToken": {"type": "string"},
            },
            ["programId"],
        ),
        _handle_marketo_get_program_members,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_emails",
        "List Marketo email assets.",
        _build_json_schema(
            {
                "maxReturn": {"type": "number"},
                "offset": {"type": "number"},
                "status": {"type": "string", "enum": ["approved", "draft"]},
            }
        ),
        _handle_marketo_get_emails,
    )
    _register_marketo_tool(
        registry,
        "marketo_get_email_by_id",
        "Retrieve a Marketo email asset by ID.",
        _build_json_schema({"emailId": {"type": "number"}}, ["emailId"]),
        _handle_marketo_get_email_by_id,
    )
    _register_marketo_tool(
        registry,
        "marketo_send_sample_email",
        "Send a sample email from a Marketo email asset.",
        _build_json_schema(
            {
                "emailId": {"type": "number"},
                "emailAddress": {"type": "string", "format": "email"},
                "textOnly": {"type": "boolean"},
                "leadId": {"type": "number"},
            },
            ["emailId", "emailAddress"],
        ),
        _handle_marketo_send_sample_email,
    )
