from flask import jsonify
from werkzeug.exceptions import HTTPException


ERRORS = {
    400: ("validation_error", "Invalid data"),
    401: ("unauthorized", "Authentication required"),
    403: ("forbidden", "Permission denied"),
    404: ("not_found", "Resource not found"),
    405: ("method_not_allowed", "Method not allowed"),
    500: ("internal_server_error", "Internal server error"),
}


def error_body(code, message, fields=None):
    return {"code": code, "message": message, "fields": {} if fields is None else fields}


class APIError(HTTPException):
    def __init__(self, status, message, fields=None):
        self.code = status
        self.payload = error_body(ERRORS[status][0], message, fields)
        super().__init__(description=message)


def json_error(exception):
    response = exception.get_response()
    payload = getattr(exception, "payload", None)
    if payload is None:
        payload = error_body(*ERRORS[exception.code])
    response.set_data(jsonify(payload).get_data())
    response.content_type = "application/json"
    return response


def normalize_error(response):
    status = response.status_code
    if status < 400:
        return response

    code, message = ERRORS.get(status, ("request_error", "Request failed"))
    payload = response.get_json(silent=True)
    fields = None
    if isinstance(payload, dict) and status != 500:
        legacy = payload.get("error")
        if isinstance(legacy, dict):
            payload = {**legacy, **payload}
        message = payload.get("message") or legacy or message
        if not isinstance(message, str):
            message = ERRORS.get(status, ("request_error", "Request failed"))[1]
        if isinstance(payload.get("code"), str) and payload["code"]:
            code = payload["code"]
        if isinstance(payload.get("fields"), dict):
            fields = payload["fields"]

    response.set_data(jsonify(error_body(code, message, fields)).get_data())
    response.content_type = "application/json"
    return response


def register_error_handlers(app):
    app.config["PROPAGATE_EXCEPTIONS"] = False
    app.register_error_handler(APIError, json_error)
    for status in ERRORS:
        app.register_error_handler(status, json_error)
    app.after_request(normalize_error)
