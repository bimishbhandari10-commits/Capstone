from datetime import date

from flask import Blueprint, jsonify, request

from app import db
from app.security import get_current_user, require_csrf, require_roles
from app.services.schedule_service import (
    ScheduleError,
    create_slot,
    delete_slot,
    list_slots,
    update_slot,
)


slots_bp = Blueprint('slots', __name__, url_prefix='/api/v1/slots')
SCHEDULE_ROLES = ('patient', 'receptionist', 'doctor', 'administrator')
MANAGE_ROLES = ('doctor', 'administrator')


def _positive_id(value):
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        return None
    if isinstance(value, str) and not value.isdecimal():
        return None
    parsed = int(value)
    return parsed if parsed > 0 else None


def _date_value(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.isoformat() == value else None


def _slot_body():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return None, jsonify({
            'error': {'code': 'VALIDATION_ERROR', 'message': 'A JSON object is required.'}
        }), 422
    start_at = body.get('start_at')
    end_at = body.get('end_at')
    if not isinstance(start_at, str) or not isinstance(end_at, str):
        return None, jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'start_at and end_at must be offset-qualified ISO timestamps.',
            }
        }), 422
    doctor_id = None
    if 'doctor_id' in body:
        doctor_id = _positive_id(body.get('doctor_id'))
        if doctor_id is None:
            return None, jsonify({
                'error': {'code': 'VALIDATION_ERROR', 'message': 'doctor_id must be a positive integer.'}
            }), 422
    return (doctor_id, start_at, end_at), None, None


def _slot_payload(slot):
    return {
        'slotId': slot.slot_id,
        'doctorId': slot.doctor_id,
        'startAt': slot.start_at.replace(tzinfo=None).isoformat() + 'Z',
        'endAt': slot.end_at.replace(tzinfo=None).isoformat() + 'Z',
    }


def _schedule_error(error):
    db.session.rollback()
    return jsonify({
        'error': {
            'code': error.code,
            'message': str(error),
        }
    }), error.status


@slots_bp.route('', methods=['GET'])
@require_roles(*SCHEDULE_ROLES)
def get_slots():
    raw_doctor_id = request.args.get('doctor_id')
    doctor_id = _positive_id(raw_doctor_id)
    start_date = _date_value(request.args.get('start_date'))
    end_date = _date_value(request.args.get('end_date'))
    actor = get_current_user()
    if (
        (raw_doctor_id is not None and doctor_id is None)
        or (doctor_id is None and actor.role.role_name != 'doctor')
        or start_date is None
        or end_date is None
    ):
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'A valid doctor_id (except for doctors), start_date and end_date are required.',
            }
        }), 422
    span_days = (end_date - start_date).days
    if span_days < 0 or span_days > 30:
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': 'Date range must be ordered and no longer than 31 days.',
            }
        }), 422
    try:
        items = list_slots(doctor_id, start_date, end_date, actor)
    except ScheduleError as error:
        return _schedule_error(error)
    return jsonify({'data': {'items': items}})


@slots_bp.route('', methods=['POST'])
@require_roles(*MANAGE_ROLES)
@require_csrf
def post_slot():
    body, error_response, status = _slot_body()
    if error_response is not None:
        return error_response, status
    doctor_id, start_at, end_at = body
    try:
        slot = create_slot(doctor_id, start_at, end_at, get_current_user())
    except ScheduleError as error:
        return _schedule_error(error)
    return jsonify({'data': {'slot': _slot_payload(slot)}}), 201


@slots_bp.route('/<int:slot_id>', methods=['PATCH'])
@require_roles(*MANAGE_ROLES)
@require_csrf
def patch_slot(slot_id):
    body, error_response, status = _slot_body()
    if error_response is not None:
        return error_response, status
    doctor_id, start_at, end_at = body
    if doctor_id is not None:
        return jsonify({
            'error': {'code': 'VALIDATION_ERROR', 'message': 'doctor_id cannot be changed.'}
        }), 422
    try:
        slot = update_slot(slot_id, start_at, end_at, get_current_user())
    except ScheduleError as error:
        return _schedule_error(error)
    return jsonify({'data': {'slot': _slot_payload(slot)}})


@slots_bp.route('/<int:slot_id>', methods=['DELETE'])
@require_roles(*MANAGE_ROLES)
@require_csrf
def remove_slot(slot_id):
    try:
        delete_slot(slot_id, get_current_user())
    except ScheduleError as error:
        return _schedule_error(error)
    return '', 204
