from flask import Blueprint, current_app, jsonify, request
from sqlalchemy.exc import IntegrityError

from app import db
from app.security import (
    CSRF_COOKIE_NAME,
    SESSION_COOKIE_NAME,
    generate_token,
    get_current_user,
    issue_session,
    login_rate_limiter,
    normalize_email,
    require_csrf,
    revoke_session,
    validate_registration,
)
from app.services.auth_service import (
    DuplicateEmailError,
    InactiveAccountError,
    InvalidCredentialsError,
    authenticate,
    register_patient,
    user_payload,
)
from app.services.schedule_service import clinic_schedule_config

auth_bp = Blueprint('auth', __name__, url_prefix='/api/v1/auth')


def set_cookie(response, name: str, value: str, *, max_age: int | None = None, httponly: bool) -> None:
    response.set_cookie(
        name,
        value,
        max_age=max_age,
        httponly=httponly,
        secure=current_app.config['SESSION_COOKIE_SECURE'],
        samesite=current_app.config['SESSION_COOKIE_SAMESITE'],
        path='/',
    )


@auth_bp.route('/csrf', methods=['GET'])
def csrf():
    token = generate_token()
    response = jsonify({'data': {'csrfToken': token}})
    set_cookie(response, CSRF_COOKIE_NAME, token, httponly=False)
    return response


@auth_bp.route('/register', methods=['POST'])
@require_csrf
def register():
    body = request.get_json(silent=True)
    if body is None:
        body = {}
    if not isinstance(body, dict):
        return jsonify({
            'error': {'code': 'VALIDATION_ERROR', 'message': 'A JSON object is required.'}
        }), 422
    name = body.get('name')
    email = body.get('email')
    password = body.get('password')
    contact_number = body.get('contactNumber')

    if not isinstance(name, str) or not isinstance(email, str) or not isinstance(password, str):
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'Name, email and password are required.',
            }
        }), 422

    if contact_number is not None and not isinstance(contact_number, str):
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'Contact number must be a string.',
                'details': {'contactNumber': 'Contact number must be a string.'},
            }
        }), 422

    errors = validate_registration(name, email, password, contact_number)
    if errors:
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'Please correct the highlighted fields.',
                'details': errors,
            }
        }), 422

    try:
        user = register_patient(name, email, password, contact_number)
        print("User registered successfully:", user)
        db.session.commit()
    except DuplicateEmailError:
        db.session.rollback()
        return jsonify({
            'error': {
                'code': 'EMAIL_EXISTS',
                'message': 'An account with this email already exists.',
                'details': {'email': 'Email is already in use.'},
            }
        }), 409
    except IntegrityError:
        db.session.rollback()
        return jsonify({
            'error': {
                'code': 'EMAIL_EXISTS',
                'message': 'An account with this email already exists.',
                'details': {'email': 'Email is already in use.'},
            }
        }), 409

    return jsonify({'data': {'user': user_payload(user)}}), 201


@auth_bp.route('/login', methods=['POST'])
@require_csrf
def login():
    body = request.get_json(silent=True)
    if body is None:
        body = {}
    if not isinstance(body, dict):
        return jsonify({
            'error': {'code': 'VALIDATION_ERROR', 'message': 'A JSON object is required.'}
        }), 422
    email = body.get('email')
    password = body.get('password')
    if not isinstance(email, str) or not isinstance(password, str) or not email.strip() or not password:
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'Email and password are required.',
            }
        }), 422

    key = f'{request.remote_addr or "unknown"}:{normalize_email(email)}'
    if login_rate_limiter.is_limited(key):
        return jsonify({
            'error': {
                'code': 'LOGIN_LIMITED',
                'message': 'Too many failed login attempts. Try again later.',
            }
        }), 429

    try:
        user = authenticate(email, password)
    except InactiveAccountError:
        login_rate_limiter.record_failure(key)
        db.session.rollback()
        return jsonify({
            'error': {
                'code': 'INACTIVE_ACCOUNT',
                'message': 'This account is inactive.',
            }
        }), 403
    except InvalidCredentialsError:
        login_rate_limiter.record_failure(key)
        db.session.rollback()
        return jsonify({
            'error': {
                'code': 'INVALID_CREDENTIALS',
                'message': 'Email or password is incorrect.',
            }
        }), 401

    login_rate_limiter.clear(key)

    token = issue_session(user)
    db.session.commit()
    response = jsonify({'data': {'user': user_payload(user)}})
    set_cookie(
        response,
        SESSION_COOKIE_NAME,
        token,
        max_age=int(current_app.config['SESSION_TTL_MINUTES']) * 60,
        httponly=True,
    )
    return response


@auth_bp.route('/me', methods=['GET'])
def me():
    user = get_current_user()
    if user is None:
        return jsonify({'data': {'user': None}}), 200
    return jsonify({'data': {'user': user_payload(user)}})


@auth_bp.route('/logout', methods=['POST'])
@require_csrf
def logout():
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if token:
        revoke_session(token)
        db.session.commit()
    response = jsonify({'data': {'loggedOut': True}})
    set_cookie(response, SESSION_COOKIE_NAME, '', max_age=0, httponly=True)
    return response


@auth_bp.route('/config', methods=['GET'])
def config():
    return jsonify({
        'data': {
            'clinicName': 'SmartCare Clinic',
            **clinic_schedule_config(),
        }
    })
