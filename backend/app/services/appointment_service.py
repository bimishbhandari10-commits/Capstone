import json
import re
from datetime import date, datetime, time, timedelta, timezone

from flask import current_app
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from app import db
from app.models import (
    Appointment,
    AppointmentStatus,
    AuditLog,
    Doctor,
    Notification,
    NotificationStatus,
    NotificationType,
    Patient,
    Reservation,
    Slot,
    User,
)
from app.schedule_policy import load_schedule_policy
from app.security import hash_token
from app.services.notification_events import (
    create_booking_notification_events,
    create_reschedule_notification_events,
)


_IDEMPOTENCY_KEY_PATTERN = re.compile(r'^[A-Za-z0-9._:-]{1,128}$')
_BOOKING_ROLES = {'patient', 'receptionist'}
_READ_ROLES = {'patient', 'receptionist', 'doctor'}


class AppointmentError(Exception):
    def __init__(self, message: str, code: str = 'APPOINTMENT_CONFLICT', status: int = 409):
        super().__init__(message)
        self.code = code
        self.status = status


def validate_idempotency_key(value: str | None) -> str:
    if not isinstance(value, str) or not _IDEMPOTENCY_KEY_PATTERN.fullmatch(value):
        raise AppointmentError(
            'A valid Idempotency-Key header is required.',
            'VALIDATION_ERROR',
            422,
        )
    return value


def _request_fingerprint(slot_id: int, patient_id: int) -> str:
    canonical = json.dumps(
        {'patient_id': patient_id, 'slot_id': slot_id},
        sort_keys=True,
        separators=(',', ':'),
    )
    return hash_token(canonical)


def _active_patient(patient_id: int) -> Patient | None:
    return db.session.execute(
        select(Patient)
        .join(Patient.user)
        .where(Patient.patient_id == patient_id, User.active.is_(True))
        .with_for_update()
    ).scalar_one_or_none()


def _is_reservation_conflict(error: IntegrityError) -> bool:
    message = str(error.orig).lower()
    duplicate = 'duplicate' in message or 'unique constraint' in message
    return duplicate and 'reservation' in message and (
        'slot_id' in message or 'primary' in message
    )


def _appointment_options():
    return (
        selectinload(Appointment.patient).selectinload(Patient.user),
        selectinload(Appointment.slot)
        .selectinload(Slot.doctor)
        .selectinload(Doctor.user),
    )


def _load_appointment(appointment_id: int) -> Appointment | None:
    return db.session.execute(
        select(Appointment)
        .where(Appointment.appointment_id == appointment_id)
        .options(*_appointment_options())
    ).scalar_one_or_none()


def book_appointment(
    slot_id: int,
    requested_patient_id: int | None,
    actor: User,
    idempotency_key: str,
) -> tuple[Appointment, bool]:
    role_name = actor.role.role_name
    if role_name not in _BOOKING_ROLES:
        raise AppointmentError('You may not book appointments.', 'FORBIDDEN', 403)
    if isinstance(slot_id, bool) or not isinstance(slot_id, int) or slot_id < 1:
        raise AppointmentError('slot_id must be a positive integer.', 'VALIDATION_ERROR', 422)

    if role_name == 'patient':
        if requested_patient_id is not None:
            raise AppointmentError('Patients may only book for themselves.', 'FORBIDDEN', 403)
        patient = db.session.execute(
            select(Patient).where(Patient.user_id == actor.user_id)
        ).scalar_one_or_none()
        if patient is None:
            raise AppointmentError('Patient profile not found.', 'NOT_FOUND', 404)
        patient_id = patient.patient_id
    else:
        if isinstance(requested_patient_id, bool) or not isinstance(requested_patient_id, int) or requested_patient_id < 1:
            raise AppointmentError(
                'A valid patient_id is required for receptionist booking.',
                'VALIDATION_ERROR',
                422,
            )
        patient_id = requested_patient_id

    idempotency_key = validate_idempotency_key(idempotency_key)
    key_hash = hash_token(idempotency_key)
    fingerprint = _request_fingerprint(slot_id, patient_id)

    try:
        locked_actor = db.session.execute(
            select(User)
            .where(User.user_id == actor.user_id, User.active.is_(True))
            .with_for_update()
        ).scalar_one_or_none()
        if locked_actor is None:
            raise AppointmentError('Active user not found.', 'NOT_FOUND', 404)

        prior_request = db.session.execute(
            select(AuditLog)
            .where(
                AuditLog.user_id == actor.user_id,
                AuditLog.action == 'APPOINTMENT_BOOKED',
                AuditLog.audit_metadata['idempotencyKeyHash'].as_string() == key_hash,
            )
            .with_for_update()
        ).scalar_one_or_none()
        if prior_request is not None:
            metadata = prior_request.audit_metadata or {}
            if metadata.get('payloadFingerprint') != fingerprint:
                raise AppointmentError(
                    'This Idempotency-Key was already used for a different booking.',
                    'IDEMPOTENCY_CONFLICT',
                    409,
                )
            if prior_request.resource_id is None:
                db.session.rollback()
                raise RuntimeError('Booking idempotency record has no appointment reference.')
            appointment_id = prior_request.resource_id
            db.session.rollback()
            appointment = _load_appointment(appointment_id)
            if appointment is None:
                raise RuntimeError('Booking idempotency record references a missing appointment.')
            return appointment, True

        if _active_patient(patient_id) is None:
            raise AppointmentError('Active patient not found.', 'NOT_FOUND', 404)

        slot_doctor_id = db.session.execute(
            select(Slot.doctor_id).where(Slot.slot_id == slot_id)
        ).scalar_one_or_none()
        if slot_doctor_id is None:
            raise AppointmentError('Schedule slot not found.', 'NOT_FOUND', 404)

        doctor = db.session.execute(
            select(Doctor)
            .join(Doctor.user)
            .where(Doctor.doctor_id == slot_doctor_id, User.active.is_(True))
            .with_for_update()
        ).scalar_one_or_none()
        if doctor is None:
            raise AppointmentError('Active doctor not found.', 'NOT_FOUND', 404)

        slot = db.session.execute(
            select(Slot)
            .where(Slot.slot_id == slot_id)
            .with_for_update()
        ).scalar_one_or_none()
        if slot is None:
            raise AppointmentError('Schedule slot not found.', 'NOT_FOUND', 404)
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        normalized_start = slot.start_at
        if normalized_start.tzinfo is not None:
            normalized_start = normalized_start.astimezone(timezone.utc).replace(tzinfo=None)
        if normalized_start <= now:
            raise AppointmentError('This schedule slot is no longer available.', 'SLOT_UNAVAILABLE', 409)

        reservation = db.session.execute(
            select(Reservation.slot_id)
            .where(Reservation.slot_id == slot_id)
            .with_for_update()
        ).scalar_one_or_none()
        if reservation is not None:
            raise AppointmentError('This schedule slot is no longer available.', 'SLOT_UNAVAILABLE', 409)

        appointment = Appointment(
            patient_id=patient_id,
            slot_id=slot_id,
            slot=slot,
            status=AppointmentStatus.BOOKED,
            version=1,
        )
        db.session.add(appointment)
        db.session.flush()
        db.session.add(Reservation(slot_id=slot_id, appointment_id=appointment.appointment_id))
        db.session.flush()

        reminder_lead_hours = current_app.config.get('REMINDER_LEAD_HOURS', 24)
        create_booking_notification_events(
            appointment,
            reminder_lead_hours,
            now=now,
        )
        db.session.add(AuditLog(
            user_id=actor.user_id,
            action='APPOINTMENT_BOOKED',
            resource_type='appointment',
            resource_id=appointment.appointment_id,
            audit_metadata={
                'slotId': slot_id,
                'patientId': patient_id,
                'idempotencyKeyHash': key_hash,
                'payloadFingerprint': fingerprint,
            },
        ))
        db.session.commit()
        return appointment, False
    except AppointmentError:
        db.session.rollback()
        raise
    except IntegrityError as error:
        db.session.rollback()
        if _is_reservation_conflict(error):
            raise AppointmentError(
                'This schedule slot is no longer available.',
                'SLOT_UNAVAILABLE',
                409,
            ) from None
        raise


def cancel_appointment(
    appointment_id: int,
    expected_version: int,
    actor: User,
    reason: str | None = None,
) -> Appointment:
    role_name = actor.role.role_name
    if role_name not in _BOOKING_ROLES:
        raise AppointmentError('You may not cancel appointments.', 'FORBIDDEN', 403)
    if isinstance(appointment_id, bool) or not isinstance(appointment_id, int) or appointment_id < 1:
        raise AppointmentError('appointment_id must be a positive integer.', 'VALIDATION_ERROR', 422)
    if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
        raise AppointmentError('expected_version must be a positive integer.', 'VALIDATION_ERROR', 422)
    if reason is not None:
        if not isinstance(reason, str) or len(reason) > 500:
            raise AppointmentError('reason must be a string of at most 500 characters.', 'VALIDATION_ERROR', 422)
        reason = reason.strip() or None
        if reason is not None and any(ord(character) < 32 or ord(character) == 127 for character in reason):
            raise AppointmentError('reason contains unsupported control characters.', 'VALIDATION_ERROR', 422)

    patient_id = None
    if role_name == 'patient':
        patient_id = db.session.scalar(
            select(Patient.patient_id).where(Patient.user_id == actor.user_id)
        )
        if patient_id is None:
            raise AppointmentError('Patient profile not found.', 'NOT_FOUND', 404)

    appointment_scope = select(Appointment).where(Appointment.appointment_id == appointment_id)
    if patient_id is not None:
        appointment_scope = appointment_scope.where(Appointment.patient_id == patient_id)
    schedule_query = (
        select(Appointment.slot_id, Slot.doctor_id)
        .join(Slot, Slot.slot_id == Appointment.slot_id)
        .where(Appointment.appointment_id == appointment_id)
    )
    if patient_id is not None:
        schedule_query = schedule_query.where(Appointment.patient_id == patient_id)

    try:
        target = db.session.execute(schedule_query).one_or_none()
        if target is None:
            raise AppointmentError('Appointment not found.', 'NOT_FOUND', 404)

        slot_id, doctor_id = target
        locked_doctor_id = db.session.execute(
            select(Doctor.doctor_id)
            .where(Doctor.doctor_id == doctor_id)
            .with_for_update()
        ).scalar_one_or_none()
        if locked_doctor_id is None:
            raise AppointmentError('Appointment schedule was not found.', 'NOT_FOUND', 404)

        slot = db.session.execute(
            select(Slot)
            .where(Slot.slot_id == slot_id, Slot.doctor_id == doctor_id)
            .with_for_update()
        ).scalar_one_or_none()
        if slot is None:
            raise AppointmentError('Appointment schedule was not found.', 'NOT_FOUND', 404)

        appointment = db.session.execute(
            appointment_scope.with_for_update()
        ).scalar_one_or_none()
        if appointment is None:
            raise AppointmentError('Appointment not found.', 'NOT_FOUND', 404)
        if appointment.slot_id != slot_id:
            raise AppointmentError(
                'Appointment schedule has changed. Refresh before trying again.',
                'VERSION_CONFLICT',
                409,
            )
        if appointment.version != expected_version:
            raise AppointmentError(
                'Appointment has changed. Refresh the appointment before trying again.',
                'VERSION_CONFLICT',
                409,
            )
        if appointment.status != AppointmentStatus.BOOKED:
            raise AppointmentError(
                'Only booked appointments can be cancelled.',
                'APPOINTMENT_CONFLICT',
                409,
            )

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        slot_start = slot.start_at
        if slot_start.tzinfo is not None:
            slot_start = slot_start.astimezone(timezone.utc).replace(tzinfo=None)
        if slot_start <= now:
            raise AppointmentError(
                'Only future appointments can be cancelled.',
                'APPOINTMENT_CONFLICT',
                409,
            )

        reservation = db.session.execute(
            select(Reservation)
            .where(Reservation.slot_id == appointment.slot_id)
            .with_for_update()
        ).scalar_one_or_none()
        if reservation is None or reservation.appointment_id != appointment.appointment_id:
            raise AppointmentError(
                'The appointment reservation is no longer available.',
                'APPOINTMENT_CONFLICT',
                409,
            )

        previous_version = appointment.version
        appointment.status = AppointmentStatus.CANCELLED
        appointment.version += 1
        db.session.delete(reservation)
        db.session.execute(
            update(Notification)
            .where(
                Notification.appointment_id == appointment.appointment_id,
                Notification.type == NotificationType.REMINDER,
                Notification.status == NotificationStatus.PENDING,
            )
            .values(status=NotificationStatus.SUPPRESSED)
        )
        audit_metadata = {
            'slotId': appointment.slot_id,
            'previousVersion': previous_version,
        }
        if reason is not None:
            audit_metadata['reason'] = reason
        db.session.add(AuditLog(
            user_id=actor.user_id,
            action='APPOINTMENT_CANCELLED',
            resource_type='appointment',
            resource_id=appointment.appointment_id,
            audit_metadata=audit_metadata,
        ))
        db.session.commit()
        return appointment
    except AppointmentError:
        db.session.rollback()
        raise
    except IntegrityError:
        db.session.rollback()
        raise


def reschedule_appointment(
    appointment_id: int,
    new_slot_id: int,
    expected_version: int,
    actor: User,
) -> Appointment:
    role_name = actor.role.role_name
    if role_name not in _BOOKING_ROLES:
        raise AppointmentError('You may not reschedule appointments.', 'FORBIDDEN', 403)
    if isinstance(appointment_id, bool) or not isinstance(appointment_id, int) or appointment_id < 1:
        raise AppointmentError('appointment_id must be a positive integer.', 'VALIDATION_ERROR', 422)
    if isinstance(new_slot_id, bool) or not isinstance(new_slot_id, int) or new_slot_id < 1:
        raise AppointmentError('new_slot_id must be a positive integer.', 'VALIDATION_ERROR', 422)
    if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
        raise AppointmentError('expected_version must be a positive integer.', 'VALIDATION_ERROR', 422)

    patient_id = None
    if role_name == 'patient':
        patient_id = db.session.scalar(
            select(Patient.patient_id).where(Patient.user_id == actor.user_id)
        )
        if patient_id is None:
            raise AppointmentError('Patient profile not found.', 'NOT_FOUND', 404)

    appointment_scope = select(Appointment).where(Appointment.appointment_id == appointment_id)
    schedule_query = (
        select(Appointment.slot_id, Slot.doctor_id)
        .join(Slot, Slot.slot_id == Appointment.slot_id)
        .where(Appointment.appointment_id == appointment_id)
    )
    if patient_id is not None:
        appointment_scope = appointment_scope.where(Appointment.patient_id == patient_id)
        schedule_query = schedule_query.where(Appointment.patient_id == patient_id)

    try:
        current_schedule = db.session.execute(schedule_query).one_or_none()
        if current_schedule is None:
            raise AppointmentError('Appointment not found.', 'NOT_FOUND', 404)
        old_slot_id, old_doctor_id = current_schedule
        if new_slot_id == old_slot_id:
            raise AppointmentError(
                'Choose a different appointment slot.',
                'VALIDATION_ERROR',
                422,
            )

        new_doctor_id = db.session.scalar(
            select(Slot.doctor_id).where(Slot.slot_id == new_slot_id)
        )
        if new_doctor_id is None:
            raise AppointmentError('Schedule slot not found.', 'NOT_FOUND', 404)

        doctor_ids = sorted({old_doctor_id, new_doctor_id})
        for doctor_id in doctor_ids:
            locked_doctor_id = db.session.execute(
                select(Doctor.doctor_id)
                .join(Doctor.user)
                .where(Doctor.doctor_id == doctor_id, User.active.is_(True))
                .with_for_update()
            ).scalar_one_or_none()
            if locked_doctor_id is None:
                raise AppointmentError('Active doctor not found.', 'NOT_FOUND', 404)

        slot_ids = sorted({old_slot_id, new_slot_id})
        slots_by_id = {}
        for slot_id in slot_ids:
            slot = db.session.execute(
                select(Slot)
                .where(Slot.slot_id == slot_id)
                .with_for_update()
            ).scalar_one_or_none()
            if slot is not None:
                slots_by_id[slot_id] = slot
        old_slot = slots_by_id.get(old_slot_id)
        new_slot = slots_by_id.get(new_slot_id)
        if old_slot is None or new_slot is None:
            raise AppointmentError('Schedule slot not found.', 'NOT_FOUND', 404)
        if old_slot.doctor_id != old_doctor_id or new_slot.doctor_id != new_doctor_id:
            raise AppointmentError(
                'Schedule details changed. Refresh and try again.',
                'APPOINTMENT_CONFLICT',
                409,
            )

        appointment = db.session.execute(
            appointment_scope.with_for_update()
        ).scalar_one_or_none()
        if appointment is None:
            raise AppointmentError('Appointment not found.', 'NOT_FOUND', 404)
        if appointment.slot_id != old_slot_id:
            raise AppointmentError(
                'Appointment has changed. Refresh before trying again.',
                'VERSION_CONFLICT',
                409,
            )
        if appointment.version != expected_version:
            raise AppointmentError(
                'Appointment has changed. Refresh before trying again.',
                'VERSION_CONFLICT',
                409,
            )
        if appointment.status != AppointmentStatus.BOOKED:
            raise AppointmentError(
                'Only booked appointments can be rescheduled.',
                'APPOINTMENT_CONFLICT',
                409,
            )

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        old_start = old_slot.start_at
        if old_start.tzinfo is not None:
            old_start = old_start.astimezone(timezone.utc).replace(tzinfo=None)
        new_start = new_slot.start_at
        if new_start.tzinfo is not None:
            new_start = new_start.astimezone(timezone.utc).replace(tzinfo=None)
        if old_start <= now:
            raise AppointmentError(
                'Past appointments cannot be rescheduled.',
                'APPOINTMENT_CONFLICT',
                409,
            )
        if new_start <= now:
            raise AppointmentError(
                'The selected schedule slot is no longer available.',
                'SLOT_UNAVAILABLE',
                409,
            )

        reservations_by_slot = {}
        for slot_id in slot_ids:
            reservation = db.session.execute(
                select(Reservation)
                .where(Reservation.slot_id == slot_id)
                .with_for_update()
            ).scalar_one_or_none()
            if reservation is not None:
                reservations_by_slot[slot_id] = reservation
        old_reservation = reservations_by_slot.get(old_slot_id)
        if old_reservation is None or old_reservation.appointment_id != appointment_id:
            raise AppointmentError(
                'The current appointment reservation is unavailable.',
                'APPOINTMENT_CONFLICT',
                409,
            )
        if new_slot_id in reservations_by_slot:
            raise AppointmentError(
                'The selected schedule slot is no longer available.',
                'SLOT_UNAVAILABLE',
                409,
            )

        previous_version = appointment.version
        db.session.delete(old_reservation)
        db.session.flush()
        appointment.slot_id = new_slot_id
        appointment.slot = new_slot
        appointment.version += 1
        db.session.add(Reservation(
            slot_id=new_slot_id,
            appointment_id=appointment.appointment_id,
        ))
        db.session.execute(
            update(Notification)
            .where(
                Notification.appointment_id == appointment.appointment_id,
                Notification.type == NotificationType.REMINDER,
                Notification.status == NotificationStatus.PENDING,
            )
            .values(status=NotificationStatus.SUPPRESSED)
        )
        create_reschedule_notification_events(
            appointment,
            current_app.config.get('REMINDER_LEAD_HOURS', 24),
            now=now,
        )
        db.session.add(AuditLog(
            user_id=actor.user_id,
            action='APPOINTMENT_RESCHEDULED',
            resource_type='appointment',
            resource_id=appointment.appointment_id,
            audit_metadata={
                'oldSlotId': old_slot_id,
                'newSlotId': new_slot_id,
                'previousVersion': previous_version,
            },
        ))
        db.session.commit()
        return appointment
    except AppointmentError:
        db.session.rollback()
        raise
    except IntegrityError as error:
        db.session.rollback()
        if _is_reservation_conflict(error):
            raise AppointmentError(
                'The selected schedule slot is no longer available.',
                'SLOT_UNAVAILABLE',
                409,
            ) from None
        raise


def _appointment_query(actor: User, patient_id: int | None = None):
    role_name = actor.role.role_name
    if role_name not in _READ_ROLES:
        raise AppointmentError('You may not view appointments.', 'FORBIDDEN', 403)

    statement = select(Appointment).join(Appointment.slot)
    if role_name == 'patient':
        patient = db.session.execute(
            select(Patient.patient_id).where(Patient.user_id == actor.user_id)
        ).scalar_one_or_none()
        if patient is None:
            raise AppointmentError('Patient profile not found.', 'NOT_FOUND', 404)
        statement = statement.where(Appointment.patient_id == patient)
    elif role_name == 'doctor':
        doctor_id = db.session.execute(
            select(Doctor.doctor_id).where(Doctor.user_id == actor.user_id)
        ).scalar_one_or_none()
        if doctor_id is None:
            raise AppointmentError('Doctor profile not found.', 'NOT_FOUND', 404)
        statement = statement.where(Slot.doctor_id == doctor_id)
    elif patient_id is not None:
        statement = statement.where(Appointment.patient_id == patient_id)
    return statement


def _date_bounds(start_date: date | None, end_date: date | None):
    if start_date is None and end_date is None:
        return None, None
    if start_date is None or end_date is None or end_date < start_date:
        raise AppointmentError(
            'start_date and end_date must be supplied as an ordered pair.',
            'VALIDATION_ERROR',
            422,
        )
    if (end_date - start_date).days > 365:
        raise AppointmentError('Date range cannot exceed 366 days.', 'VALIDATION_ERROR', 422)
    policy = load_schedule_policy(current_app.config)
    start_bound = datetime.combine(start_date, time.min, tzinfo=policy.timezone)
    end_bound = datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=policy.timezone)
    return (
        start_bound.astimezone(timezone.utc).replace(tzinfo=None),
        end_bound.astimezone(timezone.utc).replace(tzinfo=None),
    )


def list_appointments(
    actor: User,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    status: AppointmentStatus | None = None,
    patient_id: int | None = None,
    page: int = 1,
    limit: int = 20,
) -> tuple[list[Appointment], int]:
    if page < 1 or limit < 1 or limit > 100:
        raise AppointmentError('page and limit must be within their allowed ranges.', 'VALIDATION_ERROR', 422)
    if patient_id is not None and actor.role.role_name != 'receptionist':
        raise AppointmentError('Only receptionists may filter by patient.', 'FORBIDDEN', 403)

    statement = _appointment_query(actor, patient_id)
    start_bound, end_bound = _date_bounds(start_date, end_date)
    if start_bound is not None:
        statement = statement.where(Slot.start_at >= start_bound, Slot.start_at < end_bound)
    if status is not None:
        statement = statement.where(Appointment.status == status)

    total = db.session.scalar(
        select(func.count()).select_from(statement.order_by(None).subquery())
    ) or 0
    items = db.session.execute(
        statement
        .options(*_appointment_options())
        .order_by(Slot.start_at.desc(), Appointment.appointment_id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    ).unique().scalars().all()
    return items, total


def get_appointment(appointment_id: int, actor: User) -> Appointment:
    if isinstance(appointment_id, bool) or not isinstance(appointment_id, int) or appointment_id < 1:
        raise AppointmentError('appointment_id must be a positive integer.', 'VALIDATION_ERROR', 422)
    appointment = db.session.execute(
        _appointment_query(actor)
        .where(Appointment.appointment_id == appointment_id)
        .options(*_appointment_options())
    ).unique().scalar_one_or_none()
    if appointment is None:
        raise AppointmentError('Appointment not found.', 'NOT_FOUND', 404)
    return appointment


def appointment_payload(appointment: Appointment, actor: User) -> dict:
    payload = {
        'appointmentId': appointment.appointment_id,
        'slotId': appointment.slot_id,
        'doctor': {
            'doctorId': appointment.slot.doctor.doctor_id,
            'name': appointment.slot.doctor.user.name,
            'specialisation': appointment.slot.doctor.specialisation,
        },
        'startAt': _utc_iso(appointment.slot.start_at),
        'endAt': _utc_iso(appointment.slot.end_at),
        'status': appointment.status.value,
        'version': appointment.version,
    }
    if actor.role.role_name != 'patient':
        payload['patient'] = {
            'patientId': appointment.patient.patient_id,
            'name': appointment.patient.user.name,
        }
    return payload


def _utc_iso(value: datetime) -> str:
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value.isoformat() + 'Z'
