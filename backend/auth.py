from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt, verify_jwt_in_request


ROLE_ORDER = {"viewer": 1, "analyst": 2, "admin": 3}


def require_role(min_role):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            role = claims.get("role", "viewer")
            if ROLE_ORDER.get(role, 0) < ROLE_ORDER[min_role]:
                return jsonify({"error": "insufficient_role", "required": min_role}), 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator
