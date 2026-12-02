"""Vehicle Service API (Flask) - implements the Vehicle Service Spec.

Run:
    export VEHICLE_API_KEY="<your secret>"   # never commit this value
    python -m app.main                        # listens on http://localhost:5000
"""
import hmac
import os
import threading

from flask import Flask, jsonify, request

API_KEY_HEADER = "X-API-Key"  # same header the generated SDK sends
FIELDS = ("nickName", "vin", "make", "model", "year", "miles")
REQUIRED = ("vin",)

app = Flask(__name__)

_lock = threading.Lock()
_vehicles = {}  # id -> vehicle dict
_next_id = 1


def _msg(message, status):
    return jsonify({"message": message}), status


@app.before_request
def require_api_key():
    expected = os.environ.get("VEHICLE_API_KEY")
    if not expected:
        return _msg("Server is missing API key configuration.", 500)
    provided = request.headers.get(API_KEY_HEADER, "")
    if not hmac.compare_digest(provided.encode(), expected.encode()):
        return _msg("Unauthorized: missing or invalid API key.", 401)


@app.errorhandler(404)
def not_found(_e):
    return _msg("Resource not found.", 404)


@app.errorhandler(405)
def bad_method(_e):
    return _msg("Method not allowed.", 405)


@app.errorhandler(Exception)
def unexpected(_e):
    app.logger.exception("Unhandled error")
    return _msg("An unexpected error occurred.", 500)


def _validate(body, require=True):
    """Return an error message, or None if the body is valid."""
    if not isinstance(body, dict):
        return "Bad request body."
    if require:
        for field in REQUIRED:
            if body.get(field) in (None, ""):
                return f"Request body missing required attribute: {field}"
    for field in ("nickName", "vin", "make", "model", "year"):
        if field in body and not isinstance(body[field], str):
            return f"Attribute {field} must be a string."
    if "miles" in body and (
        isinstance(body["miles"], bool) or not isinstance(body["miles"], int)
    ):
        return "Attribute miles must be an integer."
    return None


def _find_by_vin(vin, exclude_id=None):
    for v in _vehicles.values():
        if v["vin"] == vin and v["id"] != exclude_id:
            return v
    return None


@app.get("/vehicles")
def get_all_vehicles():
    with _lock:
        return jsonify(list(_vehicles.values())), 200


@app.post("/vehicles")
def create_vehicle():
    global _next_id
    body = request.get_json(silent=True)
    error = _validate(body)
    if error:
        return _msg(error, 400)
    with _lock:
        existing = _find_by_vin(body["vin"])
        if existing:
            return _msg(
                f"Vehicle with VIN {body['vin']} already exists. "
                f"Existing vehicle ID: {existing['id']}",
                409,
            )
        vehicle = {"id": _next_id}
        for f in FIELDS:
            if f in body:
                vehicle[f] = body[f]
        _vehicles[_next_id] = vehicle
        _next_id += 1
        return jsonify(vehicle), 201


@app.get("/vehicles/<int:vehicle_id>")
def get_vehicle(vehicle_id):
    with _lock:
        vehicle = _vehicles.get(vehicle_id)
    if not vehicle:
        return _msg(f"Vehicle with id: {vehicle_id} not found.", 404)
    return jsonify(vehicle), 200


@app.patch("/vehicles/<int:vehicle_id>")
def update_vehicle(vehicle_id):
    body = request.get_json(silent=True)
    error = _validate(body, require=False)
    if error:
        return _msg(error, 400)
    with _lock:
        vehicle = _vehicles.get(vehicle_id)
        if not vehicle:
            return _msg(f"Vehicle with id: {vehicle_id} not found.", 404)
        if "vin" in body:
            existing = _find_by_vin(body["vin"], exclude_id=vehicle_id)
            if existing:
                return _msg(
                    f"Vehicle with VIN {body['vin']} already exists. "
                    f"Existing vehicle ID: {existing['id']}",
                    409,
                )
        for f in FIELDS:
            if f in body:
                vehicle[f] = body[f]
        return jsonify(vehicle), 200


@app.delete("/vehicles/<int:vehicle_id>")
def delete_vehicle(vehicle_id):
    with _lock:
        if vehicle_id not in _vehicles:
            return _msg(f"Vehicle with id: {vehicle_id} not found.", 404)
        del _vehicles[vehicle_id]
    return "", 204


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)))
