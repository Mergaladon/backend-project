from flask import g, jsonify, request
from flask import jsonify, request
from datetime import timezone as _event_timezone
from .models import Event as _OwnedEvent
from .api_errors import APIError


def list_owned_events():
    raw_page = request.args.get("page")
    raw_per_page = request.args.get("per_page")
    if raw_page is None and raw_per_page is None:
        raw_page, raw_per_page = "1", "20"

    errors = {}
    values = {}
    for field, raw in (("page", raw_page), ("per_page", raw_per_page)):
        if raw is None:
            errors[field] = f"{field} is required when the other pagination parameter is supplied."
            continue
        try:
            value = int(raw) if raw.isascii() and raw.isdecimal() else 0
        except ValueError:
            value = 0
        if value < 1 or (field == "per_page" and value > 50):
            errors[field] = ("per_page must be an integer from 1 to 50."
                             if field == "per_page" else "page must be a positive integer.")
        else:
            values[field] = value
    if errors:
        raise APIError(400, "Invalid data", errors)

    page, per_page = values["page"], values["per_page"]
    owned_events = _OwnedEvent.query.filter_by(user_id=g.current_user_id)
    total = owned_events.count()
    pages = (total + per_page - 1) // per_page
    items = []
    if page <= pages:
        offset = (page - 1) * per_page
        items = owned_events.order_by(_OwnedEvent.id).offset(offset).limit(per_page).all()

    return jsonify(
        items=[_event_json(event) for event in items],
        page=page,
        per_page=per_page,
        total=total,
        pages=pages,
    ), 200


def _event_json(event):
    return {
        "id": event.id,
        "title": event.title,
        "description": event.description,
        "starts_at": _event_utc_isoformat(event.starts_at),
        "location": event.location,
        "created_at": _event_utc_isoformat(event.created_at),
        "user_id": event.user_id,
    }


def _event_utc_isoformat(value):
    if value.tzinfo is None:
        value = value.replace(tzinfo=_event_timezone.utc)
    return value.astimezone(_event_timezone.utc).isoformat()
