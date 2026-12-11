from datetime import datetime, time, timedelta

from flask import current_app
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import Appointment, Doctor, Reservation, Slot, User
from app.schedule_policy import (
    SlotValidationError,
    WEEKDAY_NAMES,
    load_schedule_policy,
    validate_slot_window,
)
from app.validation import (
    as_utc_naive,
    is_future_timestamp,
    is_positive_int,
    is_valid_date_range,
    utc_now_naive,
)


class ScheduleError(Exception):
    def __init__(self, message, code='SCHEDULE_CONFLICT', status=409):
        super().__init__(message)
        self.code = code
        self.status = status


def clinic_schedule_config():
    policy = load_schedule_policy(current_app.config)
    return {
        'timezone': policy.timezone_name,
        'openTime': policy.opening_time.strftime('%H:%M'),
        'closeTime': policy.closing_time.strftime('%H:%M'),
        'operatingDays': [day for day in range(7) if day in policy.operating_days],
        'operatingDayNames': [
            name for day, name in enumerate(WEEKDAY_NAMES)
            if day in policy.operating_days
        ],
        'slotDurationMinutes': policy.slot_duration_minutes,
    }


def _validate_slot_window(start_at, end_at):
    policy = load_schedule_policy(current_app.config)
    try:
        return validate_slot_window(start_at, end_at, policy)
    except SlotValidationError as error:
        raise ScheduleError(str(error), 'VALIDATION_ERROR', 422) from None


def _active_doctor(doctor_id: int) -> Doctor | None:
    return db.session.execute(
        select(Doctor)
        .join(Doctor.user)
        .where(Doctor.doctor_id == doctor_id, User.active.is_(True))
    ).scalar_one_or_none()


def list_slots(doctor_id: int | None, start_date, end_date, actor: User):
    if not is_valid_date_range(start_date, end_date, max_days=31):
        raise ScheduleError(
            'Date range must be ordered and no longer than 31 days.',
            'VALIDATION_ERROR',
            422,
        )
    policy = load_schedule_policy(current_app.config)
    start_bound = datetime.combine(start_date, time.min, tzinfo=policy.timezone)
    end_bound = datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=policy.timezone)
    start_utc = as_utc_naive(start_bound)
    end_utc = as_utc_naive(end_bound)

    if actor.role.role_name == 'doctor':
        if actor.doctor is None:
            raise ScheduleError('Doctor profile not found.', 'NOT_FOUND', 404)
        if doctor_id is not None and actor.doctor.doctor_id != doctor_id:
            raise ScheduleError('You may only view your own schedule.', 'FORBIDDEN', 403)
        doctor_id = actor.doctor.doctor_id
    elif doctor_id is None:
        raise ScheduleError('doctor_id is required.', 'VALIDATION_ERROR', 422)

    doctor = _active_doctor(doctor_id)
    if doctor is None:
        raise ScheduleError('Doctor not found.', 'NOT_FOUND', 404)

    query = (
        db.session.query(Slot, Reservation.slot_id)
        .outerjoin(Reservation, Reservation.slot_id == Slot.slot_id)
        .filter(
            Slot.doctor_id == doctor_id,
            Slot.start_at >= start_utc,
            Slot.start_at < end_utc,
        )
    )
    booking_user = actor.role.role_name in {'patient', 'receptionist'}
    now = utc_now_naive()
    if booking_user:
        query = query.filter(Slot.start_at > now, Reservation.slot_id.is_(None))

    slots = query.order_by(Slot.start_at.asc(), Slot.slot_id.asc()).all()
    return [
        {
            'slotId': slot.slot_id,
            'doctorId': slot.doctor_id,
            'startAt': _utc_iso(slot.start_at),
            'endAt': _utc_iso(slot.end_at),
            'available': is_future_timestamp(slot.start_at, now) and reserved_slot_id is None,
        }
        for slot, reserved_slot_id in slots
    ]


def _utc_iso(value: datetime) -> str:
    return as_utc_naive(value).isoformat() + 'Z'


def _resolve_doctor_id(doctor_id, actor: User, *, required_for_admin=True):
    if doctor_id is not None and not is_positive_int(doctor_id):
        raise ScheduleError('doctor_id must be a positive integer.', 'VALIDATION_ERROR', 422)
    if actor.role.role_name == 'doctor':
        if actor.doctor is None:
            raise ScheduleError('Doctor profile not found.', 'NOT_FOUND', 404)
        if doctor_id is not None and doctor_id != actor.doctor.doctor_id:
            raise ScheduleError('You may only manage your own schedule.', 'FORBIDDEN', 403)
        return actor.doctor.doctor_id
    if actor.role.role_name == 'administrator':
        if doctor_id is None and required_for_admin:
            raise ScheduleError('doctor_id is required.', 'VALIDATION_ERROR', 422)
        if doctor_id is None:
            return None
        if _active_doctor(doctor_id) is None:
            raise ScheduleError('Active doctor not found.', 'NOT_FOUND', 404)
        return doctor_id
    raise ScheduleError('You may not manage schedules.', 'FORBIDDEN', 403)


def _lock_doctor(doctor_id: int) -> Doctor:
    doctor = db.session.execute(
        select(Doctor)
        .join(Doctor.user)
        .where(Doctor.doctor_id == doctor_id, User.active.is_(True))
        .with_for_update()
    ).scalar_one_or_none()
    if doctor is None:
        raise ScheduleError('Active doctor not found.', 'NOT_FOUND', 404)
    return doctor


def _ensure_no_overlap(doctor_id: int, start_at: datetime, end_at: datetime, exclude_slot_id=None):
    query = Slot.query.filter(
        Slot.doctor_id == doctor_id,
        Slot.start_at < end_at,
        Slot.end_at > start_at,
    )
    if exclude_slot_id is not None:
        query = query.filter(Slot.slot_id != exclude_slot_id)
    if query.with_for_update().first() is not None:
        raise ScheduleError('The requested time overlaps an existing slot.', 'SLOT_UNAVAILABLE', 409)


def _ensure_future_slot(slot: Slot):
    if not is_future_timestamp(slot.start_at):
        raise ScheduleError('Past schedule slots cannot be changed.', 'SLOT_UNAVAILABLE', 409)


def _is_duplicate_slot_start(error: IntegrityError) -> bool:
    return 'uq_slots_doctor_start' in str(error.orig)


def create_slot(doctor_id, start_at, end_at, actor: User):
    resolved_doctor_id = _resolve_doctor_id(doctor_id, actor)
    start_utc, end_utc = _validate_slot_window(start_at, end_at)
    _lock_doctor(resolved_doctor_id)
    try:
        _ensure_no_overlap(resolved_doctor_id, start_utc, end_utc)
        slot = Slot(doctor_id=resolved_doctor_id, start_at=start_utc, end_at=end_utc)
        db.session.add(slot)
        db.session.commit()
    except ScheduleError:
        db.session.rollback()
        raise
    except IntegrityError as error:
        db.session.rollback()
        if _is_duplicate_slot_start(error):
            raise ScheduleError(
                'The requested time overlaps an existing slot.',
                'SLOT_UNAVAILABLE',
                409,
            ) from None
        raise
    return slot


def _get_managed_slot(slot_id: int, actor: User):
    slot = db.session.execute(
        select(Slot).where(Slot.slot_id == slot_id).with_for_update()
    ).scalar_one_or_none()
    if slot is None:
        raise ScheduleError('Slot not found.', 'NOT_FOUND', 404)
    _resolve_doctor_id(slot.doctor_id, actor)
    return slot


def _has_appointment(slot_id: int) -> bool:
    statement = (
        select(Appointment.appointment_id)
        .where(Appointment.slot_id == slot_id)
        .with_for_update()
    )
    return db.session.execute(statement).first() is not None


def update_slot(slot_id: int, start_at, end_at, actor: User):
    if not is_positive_int(slot_id):
        raise ScheduleError('slot_id must be a positive integer.', 'VALIDATION_ERROR', 422)
    existing = db.session.get(Slot, slot_id)
    if existing is None:
        raise ScheduleError('Slot not found.', 'NOT_FOUND', 404)
    _resolve_doctor_id(existing.doctor_id, actor)
    _lock_doctor(existing.doctor_id)
    try:
        slot = _get_managed_slot(slot_id, actor)
        if _has_appointment(slot_id):
            raise ScheduleError('A slot referenced by an appointment cannot be changed.', 'SLOT_REFERENCED', 409)
        _ensure_future_slot(slot)

        start_utc, end_utc = _validate_slot_window(start_at, end_at)
        _ensure_no_overlap(slot.doctor_id, start_utc, end_utc, exclude_slot_id=slot_id)
        slot.start_at = start_utc
        slot.end_at = end_utc
        db.session.commit()
    except ScheduleError:
        db.session.rollback()
        raise
    except IntegrityError as error:
        db.session.rollback()
        if _is_duplicate_slot_start(error):
            raise ScheduleError(
                'The requested time overlaps an existing slot.',
                'SLOT_UNAVAILABLE',
                409,
            ) from None
        raise
    return slot


def delete_slot(slot_id: int, actor: User):
    if not is_positive_int(slot_id):
        raise ScheduleError('slot_id must be a positive integer.', 'VALIDATION_ERROR', 422)
    existing = db.session.get(Slot, slot_id)
    if existing is None:
        raise ScheduleError('Slot not found.', 'NOT_FOUND', 404)
    _resolve_doctor_id(existing.doctor_id, actor)
    _lock_doctor(existing.doctor_id)
    try:
        slot = _get_managed_slot(slot_id, actor)
        if _has_appointment(slot_id):
            raise ScheduleError('A slot referenced by an appointment cannot be deleted.', 'SLOT_REFERENCED', 409)
        _ensure_future_slot(slot)
        db.session.delete(slot)
        db.session.commit()
    except ScheduleError:
        db.session.rollback()
        raise
    except IntegrityError as error:
        db.session.rollback()
        if getattr(error.orig, 'args', ())[:1] == (1451,):
            raise ScheduleError(
                'A slot referenced by an appointment cannot be deleted.',
                'SLOT_REFERENCED',
                409,
            ) from None
        raise
