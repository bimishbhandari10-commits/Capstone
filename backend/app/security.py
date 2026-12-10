import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import abort, current_app, g, request

from app import db
from app.models import Session, User


SESSION_COOKIE_NAME = 'smartcare_session'
CSRF_COOKIE_NAME = 'smartcare_csrf'


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def generate_token() -> str:
    return secrets.token_urlsafe(48)


def normalize_email(email: str) -> str:
    return email.strip().lower()


def validate_password(password: str) -> str | None:
    if len(password) < 12:
        return 'Password must contain at least 12 characters.'
    if len(password) > 128:
        return 'Password must contain no more than 128 characters.'
    return None


def validate_registration(name: str, email: str, password: str, contact_number: str | None):
    errors = {}
    if not name or len(name.strip()) < 2 or len(name.strip()) > 120:
        errors['name'] = 'Name must contain 2 to 120 characters.'
    normalized = normalize_email(email)
    if not normalized or len(normalized) > 254 or '@' not in normalized or '.' not in normalized.rsplit('@', 1)[-1]:
        errors['email'] = 'A valid email address is required.'
    password_error = validate_password(password)
    if password_error:
        errors['password'] = password_error
    if contact_number is not None and len(contact_number.strip()) > 30:
        errors['contact_number'] = 'Contact number must contain no more than 30 characters.'
    return errors


def issue_session(user: User) -> str:
    token = generate_token()
    ttl = int(current_app.config['SESSION_TTL_MINUTES'])
    session = Session(
        session_id=hash_token(token),
        user_id=user.user_id,
        expiry=utc_now() + timedelta(minutes=ttl),
    )
    db.session.add(session)
    db.session.flush()
    return token


def revoke_session(token: str) -> None:
    session = Session.query.filter_by(session_id=hash_token(token)).one_or_none()
    if session is not None and session.revoked_at is None:
        session.revoked_at = utc_now()
        db.session.flush()


def get_current_user() -> User | None:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        g.current_user = None
        return None

    session = Session.query.filter_by(session_id=hash_token(token)).one_or_none()
    if (
        session is None
        or session.revoked_at is not None
        or session.expiry <= utc_now()
    ):
        g.current_user = None
        return None

    user = db.session.get(User, session.user_id)
    if user is None or not user.active:
        g.current_user = None
        return None
    g.current_user = user
    return user


def require_auth(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = get_current_user()
        if user is None:
            abort(401)
        return view(*args, **kwargs)
    return wrapped


def require_roles(*allowed_roles: str):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = get_current_user()
            if user is None:
                abort(401)
            if user.role.role_name not in allowed_roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def require_patient_owner(patient_id_getter):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = get_current_user()
            if user is None:
                abort(401)
            if user.role.role_name != 'patient':
                abort(403)
            patient_id = patient_id_getter(*args, **kwargs)
            if user.patient is None or user.patient.patient_id != patient_id:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def validate_csrf() -> bool:
    cookie = request.cookies.get(CSRF_COOKIE_NAME)
    header = request.headers.get(current_app.config['CSRF_HEADER_NAME'], '')
    return bool(cookie and header and hmac.compare_digest(cookie, header))


def require_csrf(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if request.method not in {'GET', 'HEAD', 'OPTIONS'} and not validate_csrf():
            abort(403)
        return view(*args, **kwargs)
    return wrapped


class LoginRateLimiter:
    def __init__(self) -> None:
        self._attempts: dict[str, list[datetime]] = {}

    def is_limited(self, key: str) -> bool:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        window = int(current_app.config['LOGIN_RATE_WINDOW_SECONDS'])
        cutoff = now - timedelta(seconds=window)
        attempts = [attempt for attempt in self._attempts.get(key, []) if attempt > cutoff]
        self._attempts[key] = attempts
        return len(attempts) >= int(current_app.config['LOGIN_RATE_LIMIT'])

    def record_failure(self, key: str) -> None:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        self._attempts.setdefault(key, []).append(now)

    def clear(self, key: str) -> None:
        self._attempts.pop(key, None)


login_rate_limiter = LoginRateLimiter()
