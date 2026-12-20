from datetime import datetime, timezone

from flask import request

from .api_errors import APIError


TEXT_LIMITS = {"title": 150, "location": 255}
EVENT_FIELDS = {"title", "description", "starts_at", "location"}
REQUIRED_FIELDS = {"title": "Title", "location": "Location", "starts_at": "Start time"}


def validate_event_body(*, partial=False):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise APIError(400, "Invalid data", {"body": "Request body must be a JSON object."})
    if partial and not data:
        raise APIError(400, "Invalid data", {"body": "Provide at least one event field."})

    errors = {field: "Unknown event field." for field in data.keys() - EVENT_FIELDS}
    if not partial:
        for field, label in REQUIRED_FIELDS.items():
            if field not in data:
                errors[field] = f"{label} is required."

    cleaned = {}
    for field, limit in TEXT_LIMITS.items():
        if field not in data:
            continue
        value = data[field]
        label = field.capitalize()
        if isinstance(value, str) and 1 <= len(value.strip()) <= limit:
            cleaned[field] = value.strip()
        else:
            errors[field] = f"{label} must be 1 to {limit} characters."

    if "description" in data:
        description = data["description"]
        if description is None or isinstance(description, str):
            cleaned["description"] = description
        else:
            errors["description"] = "Description must be a string or null."

    if "starts_at" in data:
        raw_start = data["starts_at"]
        try:
            if not isinstance(raw_start, str) or "T" not in raw_start:
                raise ValueError
            start = datetime.fromisoformat(raw_start)
            if start.tzinfo is not None:
                start = start.astimezone(timezone.utc).replace(tzinfo=None)
            cleaned["starts_at"] = start
        except (ValueError, OverflowError):
            errors["starts_at"] = "Start time must be an ISO 8601 datetime."

    if errors:
        raise APIError(400, "Invalid data", errors)
    return cleaned
