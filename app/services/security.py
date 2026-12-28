"""Security helpers: authentication decorators, rate limiting, validation, and activity logging."""
import re
import time
from collections import defaultdict, deque
from functools import wraps
from flask import session, redirect, url_for, flash, request, jsonify, current_app, g
from app.extensions import db
from app.models.user import User
from app.models.activity import Activity

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

# In-memory sliding-window rate limiter keyed by (bucket, ip_or_user)
_RATE_BUCKETS: dict[tuple[str, str], deque[float]] = defaultdict(deque)


def reset_rate_limits() -> None:
    """Clear rate limit buckets (used in tests)."""
    _RATE_BUCKETS.clear()


def check_rate_limit(bucket: str, key: str, max_requests: int, window_seconds: int) -> bool:
    """Return True if request is allowed, False if rate limit exceeded."""
    now = time.monotonic()
    q = _RATE_BUCKETS[(bucket, key)]
    cutoff = now - window_seconds
    while q and q[0] < cutoff:
        q.popleft()
    if len(q) >= max_requests:
        return False
    q.append(now)
    return True


def rate_limit(bucket: str, max_config_key: str):
    """Decorator to rate-limit endpoints by IP or user."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            max_req = current_app.config.get(max_config_key, 20)
            window = current_app.config.get("RATE_LIMIT_WINDOW_SECONDS", 60)
            ident = str(session.get("user_id") or request.remote_addr or "anon")
            if not check_rate_limit(bucket, ident, max_req, window):
                if request.is_json or request.path.startswith("/api/") or "/ai/" in request.path:
                    return jsonify({
                        "ok": False,
                        "error": f"Too many requests. Please wait {window} seconds and try again."
                    }), 429
                flash(f"Too many attempts. Please wait {window} seconds and try again.", "danger")
                return redirect(request.referrer or url_for("auth.login"))
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def get_current_user() -> User | None:
    """Load and cache the authenticated user for the current request."""
    user_id = session.get("user_id")
    if hasattr(g, "_current_user") and getattr(g, "_current_user_id", None) == user_id:
        return g._current_user
    if not user_id:
        g._current_user = None
        g._current_user_id = None
        return None
    user = db.session.get(User, user_id)
    if user is None:
        session.pop("user_id", None)
        g._current_user = None
        g._current_user_id = None
        return None
    g._current_user = user
    g._current_user_id = user_id
    return user


def login_required(fn):
    """Require an authenticated session; redirect or return 401 for JSON."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if user is None:
            if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"ok": False, "error": "Authentication required."}), 401
            flash("Please sign in to access this page.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper


def validate_email(email: str) -> str | None:
    """Validate email format; return error message or None."""
    email = (email or "").strip()
    if not email or len(email) > 255 or not EMAIL_REGEX.match(email):
        return "Please enter a valid email address."
    return None


def validate_password(password: str) -> str | None:
    """Validate password strength (min 8 chars, letter + digit)."""
    if not password or len(password) < 8:
        return "Password must be at least 8 characters long."
    if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        return "Password must include at least one letter and one number."
    return None


def validate_safe_url(url: str) -> bool:
    """Ensure URL is empty or uses http/https."""
    url = (url or "").strip()
    if not url:
        return True
    return url.startswith("http://") or url.startswith("https://")


def log_activity(user_id: int, activity_type: str, title: str, description: str = "") -> None:
    """Record a recent activity entry for the dashboard."""
    entry = Activity(
        user_id=user_id,
        activity_type=activity_type[:40],
        title=title[:200],
        description=description[:300],
    )
    db.session.add(entry)
    db.session.commit()
