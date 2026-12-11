from flask import Blueprint, jsonify, request

from app import db
from app.security import get_current_user, require_csrf, require_roles
from app.services.appointment_service import (
    AppointmentError,
    appointment_payload,
    validate_idempotency_key,
)
from app.services.arrival_service import (
    ArrivalError,
    create_walk_in,
)
from app.validation import parse_iso_date, parse_positive_int


arrivals_bp = Blueprint('arrivals', __name__, url_prefix='/api/v1')


@arrivals_bp.route('/walk-ins', methods=['POST'])
@require_roles('receptionist')
@require_csrf
def post_walk_in():
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or set(body) - {'slot_id', 'patient_id', 'date'}:
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'A JSON object with slot_id and patient_id is required.',
            }
        }), 422
    if 'slot_id' not in body or 'patient_id' not in body:
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'slot_id and patient_id are required.',
            }
        }), 422

    slot_id = parse_positive_int(body.get('slot_id'))
    patient_id = parse_positive_int(body.get('patient_id'))
    if slot_id is None or patient_id is None:
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'slot_id and patient_id must be positive integers.',
            }
        }), 422

    requested_date = None
    if 'date' in body:
        requested_date = parse_iso_date(body.get('date'))
        if requested_date is None:
            return jsonify({
                'error': {
                    'code': 'VALIDATION_ERROR',
                    'message': 'date must be a valid ISO date.',
                }
            }), 422

    try:
        idempotency_key = validate_idempotency_key(
            request.headers.get('Idempotency-Key')
        )
        actor = get_current_user()
        appointment, queue, replayed = create_walk_in(
            slot_id,
            patient_id,
            actor,
            idempotency_key,
            requested_date=requested_date,
        )
    except ArrivalError as error:
        db.session.rollback()
        return jsonify({
            'error': {
                'code': error.code,
                'message': str(error),
            }
        }), error.status
    except AppointmentError as error:
        db.session.rollback()
        return jsonify({
            'error': {
                'code': error.code,
                'message': str(error),
            }
        }), error.status

    return jsonify({
        'data': {
            'appointment': appointment_payload(appointment, actor),
            'queue': queue,
            'replayed': replayed,
        }
    }), 200 if replayed else 201
