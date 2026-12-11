from flask import Blueprint, jsonify, request

from app import db
from app.models import AppointmentStatus
from app.security import get_current_user, require_csrf, require_roles
from app.validation import (
    MAX_SIGNED_INT32,
    is_positive_int,
    parse_bounded_positive_int,
    parse_iso_date,
    parse_positive_int,
)
from app.services.appointment_service import (
    AppointmentError,
    appointment_payload,
    book_appointment,
    cancel_appointment,
    get_appointment,
    list_appointments,
    reschedule_appointment,
    validate_idempotency_key,
)
from app.services.arrival_service import (
    ArrivalError,
    check_in_appointment,
    mark_no_show,
)
from app.services.queue_service import (
    QueueError,
    get_appointment_queue,
)


appointments_bp = Blueprint('appointments', __name__, url_prefix='/api/v1/appointments')
BOOKING_ROLES = ('patient', 'receptionist')
READ_ROLES = ('patient', 'receptionist', 'doctor')


def _appointment_error(error: AppointmentError):
    db.session.rollback()
    return jsonify({
        'error': {
            'code': error.code,
            'message': str(error),
        }
    }), error.status


def _arrival_error(error: ArrivalError):
    db.session.rollback()
    return jsonify({
        'error': {
            'code': error.code,
            'message': str(error),
        }
    }), error.status


def _queue_error(error: QueueError):
    db.session.rollback()
    return jsonify({
        'error': {
            'code': error.code,
            'message': str(error),
        }
    }), error.status


@appointments_bp.route('', methods=['POST'])
@require_roles(*BOOKING_ROLES)
@require_csrf
def post_appointment():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({
            'error': {'code': 'VALIDATION_ERROR', 'message': 'A JSON object is required.'}
        }), 422
    if set(body) - {'slot_id', 'patient_id'}:
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'Only slot_id and patient_id are accepted.',
            }
        }), 422

    slot_id = parse_positive_int(body.get('slot_id'))
    if slot_id is None:
        return jsonify({
            'error': {'code': 'VALIDATION_ERROR', 'message': 'slot_id must be a positive integer.'}
        }), 422

    actor = get_current_user()
    patient_id = None
    if actor.role.role_name == 'patient' and 'patient_id' in body:
        return jsonify({
            'error': {'code': 'FORBIDDEN', 'message': 'Patients may only book for themselves.'}
        }), 403
    if actor.role.role_name == 'receptionist':
        patient_id = parse_positive_int(body.get('patient_id'))
        if patient_id is None:
            return jsonify({
                'error': {
                    'code': 'VALIDATION_ERROR',
                    'message': 'A valid patient_id is required for receptionist booking.',
                }
            }), 422

    try:
        key = validate_idempotency_key(request.headers.get('Idempotency-Key'))
        appointment, replayed = book_appointment(slot_id, patient_id, actor, key)
    except AppointmentError as error:
        return _appointment_error(error)

    return jsonify({
        'data': {
            'appointment': appointment_payload(appointment, actor),
            'replayed': replayed,
        }
    }), 200 if replayed else 201


@appointments_bp.route('', methods=['GET'])
@require_roles(*READ_ROLES)
def get_appointments():
    raw_patient_id = request.args.get('patient_id')
    patient_id = parse_positive_int(raw_patient_id) if raw_patient_id is not None else None
    start_date = parse_iso_date(request.args.get('start_date')) if 'start_date' in request.args else None
    end_date = parse_iso_date(request.args.get('end_date')) if 'end_date' in request.args else None
    page = parse_bounded_positive_int(request.args.get('page'), 1, 100000)
    limit = parse_bounded_positive_int(request.args.get('limit'), 20, 100)
    raw_status = request.args.get('status')

    if (
        (raw_patient_id is not None and patient_id is None)
        or ('start_date' in request.args and start_date is None)
        or ('end_date' in request.args and end_date is None)
        or page is None
        or limit is None
    ):
        return jsonify({
            'error': {'code': 'VALIDATION_ERROR', 'message': 'Invalid appointment filter.'}
        }), 422

    status = None
    if raw_status is not None:
        try:
            status = AppointmentStatus(raw_status)
        except ValueError:
            return jsonify({
                'error': {'code': 'VALIDATION_ERROR', 'message': 'Invalid appointment status.'}
            }), 422

    actor = get_current_user()
    try:
        appointments, total = list_appointments(
            actor,
            start_date=start_date,
            end_date=end_date,
            status=status,
            patient_id=patient_id,
            page=page,
            limit=limit,
        )
    except AppointmentError as error:
        return _appointment_error(error)

    return jsonify({
        'data': {
            'items': [appointment_payload(item, actor) for item in appointments],
            'pagination': {
                'page': page,
                'limit': limit,
                'total': total,
                'pages': (total + limit - 1) // limit,
            },
        }
    })


@appointments_bp.route('/<int:appointment_id>', methods=['GET'])
@require_roles(*READ_ROLES)
def get_appointment_detail(appointment_id: int):
    actor = get_current_user()
    try:
        appointment = get_appointment(appointment_id, actor)
    except AppointmentError as error:
        return _appointment_error(error)
    return jsonify({'data': {'appointment': appointment_payload(appointment, actor)}})


@appointments_bp.route('/<int:appointment_id>/queue', methods=['GET'])
@require_roles(*READ_ROLES)
def get_appointment_queue_route(appointment_id: int):
    actor = get_current_user()
    try:
        entry = get_appointment_queue(appointment_id, actor)
    except QueueError as error:
        return _queue_error(error)
    return jsonify({'data': {'queue': entry}})


@appointments_bp.route('/<int:appointment_id>/cancel', methods=['POST'])
@require_roles('patient', 'receptionist')
@require_csrf
def post_appointment_cancellation(appointment_id: int):
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or set(body) - {'expected_version', 'reason'}:
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'A JSON object with expected_version and optional reason is required.',
            }
        }), 422

    expected_version = body.get('expected_version')
    if not is_positive_int(expected_version, MAX_SIGNED_INT32):
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'expected_version must be a positive integer.',
            }
        }), 422

    actor = get_current_user()
    try:
        appointment = cancel_appointment(
            appointment_id,
            expected_version,
            actor,
            body.get('reason'),
        )
    except AppointmentError as error:
        return _appointment_error(error)

    return jsonify({
        'data': {'appointment': appointment_payload(appointment, actor)}
    })


@appointments_bp.route('/<int:appointment_id>/reschedule', methods=['POST'])
@require_roles('patient', 'receptionist')
@require_csrf
def post_appointment_reschedule(appointment_id: int):
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or set(body) != {'new_slot_id', 'expected_version'}:
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'A JSON object with new_slot_id and expected_version is required.',
            }
        }), 422

    new_slot_id = body.get('new_slot_id')
    expected_version = body.get('expected_version')
    if (
        not is_positive_int(new_slot_id)
        or not is_positive_int(expected_version, MAX_SIGNED_INT32)
    ):
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'new_slot_id and expected_version must be positive integers.',
            }
        }), 422

    actor = get_current_user()
    try:
        appointment = reschedule_appointment(
            appointment_id,
            new_slot_id,
            expected_version,
            actor,
        )
    except AppointmentError as error:
        return _appointment_error(error)

    return jsonify({
        'data': {'appointment': appointment_payload(appointment, actor)}
    })


@appointments_bp.route('/<int:appointment_id>/check-in', methods=['POST'])
@require_roles('receptionist')
@require_csrf
def post_appointment_check_in(appointment_id: int):
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or set(body) != {'expected_version'}:
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'A JSON object with expected_version is required.',
            }
        }), 422

    expected_version = body.get('expected_version')
    if not is_positive_int(expected_version, MAX_SIGNED_INT32):
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'expected_version must be a positive integer.',
            }
        }), 422

    actor = get_current_user()
    try:
        appointment, queue, replayed = check_in_appointment(
            appointment_id,
            expected_version,
            actor,
        )
    except ArrivalError as error:
        return _arrival_error(error)

    return jsonify({
        'data': {
            'appointment': appointment_payload(appointment, actor),
            'queue': queue,
            'replayed': replayed,
        }
    })


@appointments_bp.route('/<int:appointment_id>/no-show', methods=['POST'])
@require_roles('receptionist')
@require_csrf
def post_appointment_no_show(appointment_id: int):
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or set(body) != {'expected_version'}:
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'A JSON object with expected_version is required.',
            }
        }), 422

    expected_version = body.get('expected_version')
    if not is_positive_int(expected_version, MAX_SIGNED_INT32):
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'expected_version must be a positive integer.',
            }
        }), 422

    actor = get_current_user()
    try:
        appointment = mark_no_show(appointment_id, expected_version, actor)
    except ArrivalError as error:
        return _arrival_error(error)

    return jsonify({
        'data': {'appointment': appointment_payload(appointment, actor)}
    })
