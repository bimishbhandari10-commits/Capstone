from flask import current_app
from werkzeug.security import check_password_hash, generate_password_hash

from app import db
from app.models import Patient, Role, User
from app.security import normalize_email


class DuplicateEmailError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class InactiveAccountError(Exception):
    pass


def register_patient(name: str, email: str, password: str, contact_number: str | None = None):
    normalized = normalize_email(email)
    if User.query.filter_by(email=normalized).one_or_none() is not None:
        raise DuplicateEmailError

    patient_role = Role.query.filter_by(role_name='patient').one_or_none()
    if patient_role is None:
        raise RuntimeError('Patient role is not configured.')

    user = User(
        role=patient_role,
        name=name.strip(),
        email=normalized,
        password_hash=generate_password_hash(password, method='scrypt'),
        active=True,
    )
    patient = Patient(user=user, contact_number=contact_number.strip() if contact_number else None)
    db.session.add_all([user, patient])
    db.session.flush()
    return user


def authenticate(email: str, password: str) -> User:
    normalized = normalize_email(email)
    user = User.query.filter_by(email=normalized).one_or_none()
    if user is None or not check_password_hash(user.password_hash, password):
        raise InvalidCredentialsError
    if not user.active:
        raise InactiveAccountError
    return user


def user_payload(user: User) -> dict:
    return {
        'id': user.user_id,
        'name': user.name,
        'email': user.email,
        'role': user.role.role_name,
        'active': user.active,
    }
