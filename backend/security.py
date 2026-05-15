import hashlib
import secrets
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import current_app, jsonify, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from .extensions import db
from .models import AuditLog, PasswordResetToken

_request_buckets = defaultdict(deque)


def clear_rate_limits():
    _request_buckets.clear()


def rate_limit(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        limit = current_app.config.get("RATE_LIMIT_PER_MINUTE", 120)
        key = f"{request.remote_addr}:{request.endpoint}"
        now = time.time()
        bucket = _request_buckets[key]
        while bucket and now - bucket[0] > 60:
            bucket.popleft()
        if len(bucket) >= limit:
            return jsonify({"error": "rate_limit_exceeded", "limitPerMinute": limit}), 429
        bucket.append(now)
        return fn(*args, **kwargs)

    return wrapper


def audit(action, metadata=None):
    actor_id = "anonymous"
    try:
        verify_jwt_in_request(optional=True)
        actor_id = get_jwt_identity() or "anonymous"
    except Exception:
        pass
    db.session.add(
        AuditLog(
            actor_id=str(actor_id),
            action=action,
            ip_address=request.remote_addr or "",
            user_agent=(request.headers.get("User-Agent") or "")[:255],
            metadata_json=metadata or {},
        )
    )


def create_reset_token(user_id):
    raw_token = secrets.token_urlsafe(32)
    token_hash = hash_token(raw_token)
    db.session.add(
        PasswordResetToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
        )
    )
    return raw_token


def hash_token(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()
