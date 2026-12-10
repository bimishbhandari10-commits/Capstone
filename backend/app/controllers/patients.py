from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError

from app import db
from app.security import require_csrf, require_roles, validate_registration
from app.services.auth_service import (
    DuplicateEmailError,
    register_patient,
)
from app.services.patient_directory_service import search_patients

patients_bp = Blueprint('patients', __name__, url_prefix='/api/v1/patients')


def parse_positive_int(value: str | None, default: int, maximum: int) -> int:
    try:
        parsed = int(value) if value is not None else default
    except (TypeError, ValueError):
        return -1
    if parsed < 1 or parsed > maximum:
        return -1
    return parsed


@patients_bp.route('', methods=['GET'])
@require_roles('receptionist')
def list_patients():
    page = parse_positive_int(request.args.get('page'), 1, 10000)
    limit = parse_positive_int(request.args.get('limit'), 20, 100)
    if page < 1 or limit < 1:
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'Page must be positive and limit must be between 1 and 100.',
            }
        }), 422

    search = request.args.get('search', '').strip() or None
    items, total = search_patients(search, page, limit)
    return jsonify({
        'data': {
            'items': items,
            'pagination': {
                'page': page,
                'limit': limit,
                'total': total,
                'pages': (total + limit - 1) // limit,
            },
        }
    })


@patients_bp.route('', methods=['POST'])
@require_roles('receptionist')
@require_csrf
def create_patient():
    body = request.get_json(silent=True) or {}
    name = body.get('name')
    email = body.get('email')
    password = body.get('password')
    contact_number = body.get('contactNumber')

    if not isinstance(name, str) or not isinstance(email, str) or not isinstance(password, str):
        return jsonify({
            'error': {'code': 'VALIDATION_ERROR', 'message': 'Name, email and password are required.'}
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

    return jsonify({
        'data': {
            'patient': {
                'patientId': user.patient.patient_id,
                'name': user.name,
                'email': user.email,
                'active': user.active,
                'contactNumber': user.patient.contact_number,
            }
        }
    }), 201
