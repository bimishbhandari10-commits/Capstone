from flask import Blueprint, jsonify, request

from app import db
from app.models import QueueState
from app.security import get_current_user, require_csrf, require_roles
from app.services.queue_service import (
    QueueError,
    call_next,
    list_queue,
    queue_entry_payload,
    transition_queue_entry,
)
from app.validation import (
    MAX_SIGNED_INT32,
    is_positive_int,
    parse_iso_date,
    parse_positive_int,
)


queue_bp = Blueprint('queue', __name__, url_prefix='/api/v1/queue')


def _queue_error(error: QueueError):
    db.session.rollback()
    return jsonify({
        'error': {
            'code': error.code,
            'message': str(error),
        }
    }), error.status


@queue_bp.route('', methods=['GET'])
@require_roles('receptionist', 'doctor')
def get_queue():
    raw_doctor_id = request.args.get('doctor_id')
    doctor_id = parse_positive_int(raw_doctor_id) if raw_doctor_id is not None else None
    if raw_doctor_id is not None and doctor_id is None:
        return jsonify({
            'error': {'code': 'VALIDATION_ERROR', 'message': 'doctor_id must be a positive integer.'}
        }), 422

    clinic_date = parse_iso_date(request.args.get('date')) if 'date' in request.args else None
    if 'date' in request.args and clinic_date is None:
        return jsonify({
            'error': {'code': 'VALIDATION_ERROR', 'message': 'date must be a valid ISO date.'}
        }), 422

    raw_state = request.args.get('state')
    state = None
    if raw_state is not None:
        try:
            state = QueueState(raw_state)
        except ValueError:
            return jsonify({
                'error': {'code': 'VALIDATION_ERROR', 'message': 'Invalid queue state.'}
            }), 422

    actor = get_current_user()
    try:
        entries, clinic_date = list_queue(
            actor,
            doctor_id=doctor_id,
            clinic_date=clinic_date,
            state=state,
        )
    except QueueError as error:
        return _queue_error(error)

    return jsonify({
        'data': {
            'items': [queue_entry_payload(entry) for entry in entries],
            'clinicDate': clinic_date.isoformat(),
        }
    })


@queue_bp.route('/call-next', methods=['POST'])
@require_roles('doctor')
@require_csrf
def post_call_next():
    body = request.get_json(silent=True)
    if body is None:
        body = {}
    if not isinstance(body, dict) or set(body) - {'date'}:
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'A JSON object with an optional date is required.',
            }
        }), 422

    clinic_date = None
    if 'date' in body:
        clinic_date = parse_iso_date(body.get('date'))
        if clinic_date is None:
            return jsonify({
                'error': {'code': 'VALIDATION_ERROR', 'message': 'date must be a valid ISO date.'}
            }), 422

    actor = get_current_user()
    try:
        entry = call_next(actor, clinic_date=clinic_date)
    except QueueError as error:
        return _queue_error(error)

    return jsonify({'data': {'entry': queue_entry_payload(entry)}})


@queue_bp.route('/<int:queue_id>/transition', methods=['POST'])
@require_roles('doctor', 'receptionist')
@require_csrf
def post_queue_transition(queue_id: int):
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or set(body) - {'target_state', 'expected_version', 'reason'}:
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'A JSON object with target_state and expected_version is required.',
            }
        }), 422
    if 'target_state' not in body or 'expected_version' not in body:
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'target_state and expected_version are required.',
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

    try:
        target_state = QueueState(body.get('target_state'))
    except ValueError:
        return jsonify({
            'error': {'code': 'VALIDATION_ERROR', 'message': 'Invalid target queue state.'}
        }), 422

    actor = get_current_user()
    try:
        entry = transition_queue_entry(
            queue_id,
            target_state,
            expected_version,
            actor,
            body.get('reason'),
        )
    except QueueError as error:
        return _queue_error(error)

    return jsonify({'data': {'entry': queue_entry_payload(entry)}})
