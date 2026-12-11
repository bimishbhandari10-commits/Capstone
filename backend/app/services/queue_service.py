from datetime import date, datetime, timezone

from flask import current_app
from sqlalchemy import select, update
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
    Queue,
    QueueState,
    Slot,
    User,
)
from app.schedule_policy import load_schedule_policy
from app.validation import MAX_SIGNED_INT32, as_utc_naive, is_positive_int, utc_now_naive


class QueueError(Exception):
    def __init__(self, message: str, code: str, status: int):
        super().__init__(message)
        self.code = code
        self.status = status


# Allowed queue state transitions and the roles authorised to perform them.
TRANSITION_RULES = {
    (QueueState.CALLED, QueueState.SERVING): frozenset({'doctor'}),
    (QueueState.CALLED, QueueState.SKIPPED): frozenset({'doctor'}),
    (QueueState.SKIPPED, QueueState.WAITING): frozenset({'doctor'}),
    (QueueState.SERVING, QueueState.COMPLETED): frozenset({'doctor'}),
    (QueueState.WAITING, QueueState.CANCELLED): frozenset({'receptionist'}),
    (QueueState.CALLED, QueueState.CANCELLED): frozenset({'receptionist'}),
    (QueueState.SKIPPED, QueueState.CANCELLED): frozenset({'receptionist'}),
}

# Appointment status required before, and applied by, a queue transition.
_REQUIRED_APPOINTMENT_STATUS = {
    QueueState.SERVING: AppointmentStatus.CHECKED_IN,
    QueueState.COMPLETED: AppointmentStatus.IN_CONSULTATION,
    QueueState.CANCELLED: AppointmentStatus.CHECKED_IN,
}

_APPOINTMENT_STATUS_BY_TARGET = {
    QueueState.SERVING: AppointmentStatus.IN_CONSULTATION,
    QueueState.COMPLETED: AppointmentStatus.COMPLETED,
    QueueState.CANCELLED: AppointmentStatus.CANCELLED,
}

_REASON_REQUIRED_STATES = frozenset({QueueState.SKIPPED, QueueState.CANCELLED})

_ACTIVE_STATES = (QueueState.CALLED, QueueState.SERVING)

# Roles permitted to read a single appointment's queue entry. Administrators are
# excluded because the entry exposes identifiable patient data.
_QUEUE_VIEW_ROLES = frozenset({'patient', 'receptionist', 'doctor'})


def _utc_iso(value: datetime | None) -> str | None:
    return as_utc_naive(value).isoformat() + 'Z' if value is not None else None


def _entry_options():
    return (
        selectinload(Queue.appointment).selectinload(Appointment.patient).selectinload(Patient.user),
        selectinload(Queue.appointment)
        .selectinload(Appointment.slot)
        .selectinload(Slot.doctor)
        .selectinload(Doctor.user),
    )


def queue_entry_payload(queue_entry: Queue) -> dict:
    payload = {
        'queueId': queue_entry.queue_id,
        'appointmentId': queue_entry.appointment_id,
        'doctorId': queue_entry.doctor_id,
        'clinicDate': queue_entry.clinic_date.isoformat(),
        'tokenNumber': queue_entry.token_number,
        'state': queue_entry.state.value,
        'version': queue_entry.version,
        'checkInAt': _utc_iso(queue_entry.check_in_at),
        'calledAt': _utc_iso(queue_entry.called_at),
        'serviceStartAt': _utc_iso(queue_entry.service_start_at),
        'completedAt': _utc_iso(queue_entry.completed_at),
    }
    appointment = queue_entry.appointment
    if appointment is not None:
        payload['appointmentStatus'] = appointment.status.value
        payload['startAt'] = _utc_iso(appointment.slot.start_at)
        payload['endAt'] = _utc_iso(appointment.slot.end_at)
        payload['patient'] = {
            'patientId': appointment.patient.patient_id,
            'name': appointment.patient.user.name,
        }
        payload['doctor'] = {
            'doctorId': appointment.slot.doctor.doctor_id,
            'name': appointment.slot.doctor.user.name,
        }
    return payload


def _validated_reason(reason) -> str | None:
    if reason is None:
        return None
    if not isinstance(reason, str) or len(reason) > 500:
        raise QueueError('reason must be a string of at most 500 characters.', 'VALIDATION_ERROR', 422)
    reason = reason.strip()
    if not reason:
        return None
    if any(ord(character) < 32 or ord(character) == 127 for character in reason):
        raise QueueError('reason contains unsupported control characters.', 'VALIDATION_ERROR', 422)
    return reason


def _reload_entry(queue_id: int) -> Queue:
    return db.session.execute(
        select(Queue).where(Queue.queue_id == queue_id).options(*_entry_options())
    ).scalar_one()


def list_queue(
    actor: User,
    *,
    doctor_id: int | None = None,
    clinic_date: date | None = None,
    state: QueueState | None = None,
) -> tuple[list[Queue], date]:
    role_name = actor.role.role_name
    if role_name not in ('receptionist', 'doctor'):
        raise QueueError('You may not view the queue.', 'FORBIDDEN', 403)
    if state is not None and not isinstance(state, QueueState):
        raise QueueError('Invalid queue state.', 'VALIDATION_ERROR', 422)

    if role_name == 'doctor':
        own_doctor_id = db.session.scalar(
            select(Doctor.doctor_id).where(Doctor.user_id == actor.user_id)
        )
        if own_doctor_id is None:
            raise QueueError('Doctor profile not found.', 'NOT_FOUND', 404)
        if doctor_id is not None and doctor_id != own_doctor_id:
            raise QueueError('Doctors may only view their own queue.', 'FORBIDDEN', 403)
        doctor_id = own_doctor_id
    elif doctor_id is not None and not is_positive_int(doctor_id):
        raise QueueError('doctor_id must be a positive integer.', 'VALIDATION_ERROR', 422)

    if clinic_date is None:
        policy = load_schedule_policy(current_app.config)
        clinic_date = utc_now_naive().replace(tzinfo=timezone.utc).astimezone(policy.timezone).date()
    elif not isinstance(clinic_date, date):
        raise QueueError('date must be a valid ISO date.', 'VALIDATION_ERROR', 422)

    statement = select(Queue).options(*_entry_options()).where(Queue.clinic_date == clinic_date)
    if doctor_id is not None:
        statement = statement.where(Queue.doctor_id == doctor_id)
    if state is not None:
        statement = statement.where(Queue.state == state)
    entries = db.session.execute(
        statement.order_by(Queue.check_in_at.asc(), Queue.token_number.asc())
    ).unique().scalars().all()
    return list(entries), clinic_date


def patient_queue_payload(queue_entry: Queue) -> dict:
    """Minimal patient-facing queue view: own token and state only."""
    return {
        'appointmentId': queue_entry.appointment_id,
        'tokenNumber': queue_entry.token_number,
        'state': queue_entry.state.value,
        'clinicDate': queue_entry.clinic_date.isoformat(),
        'checkInAt': _utc_iso(queue_entry.check_in_at),
    }


def get_appointment_queue(appointment_id: int, actor: User) -> dict | None:
    """Return the queue entry for one appointment, scoped to the actor's role.

    Patients receive only their own token/state; the receptionist and the
    assigned doctor receive the full staff view. A valid appointment without a
    queue entry returns ``None`` (rendered as ``data: null``).
    """
    role_name = actor.role.role_name
    if role_name not in _QUEUE_VIEW_ROLES:
        raise QueueError('You may not view this queue entry.', 'FORBIDDEN', 403)
    if not is_positive_int(appointment_id):
        raise QueueError('appointment_id must be a positive integer.', 'VALIDATION_ERROR', 422)

    appointment_scope = select(Appointment.appointment_id).where(
        Appointment.appointment_id == appointment_id
    )
    if role_name == 'patient':
        patient_id = db.session.scalar(
            select(Patient.patient_id).where(Patient.user_id == actor.user_id)
        )
        if patient_id is None:
            raise QueueError('Patient profile not found.', 'NOT_FOUND', 404)
        appointment_scope = appointment_scope.where(Appointment.patient_id == patient_id)
    elif role_name == 'doctor':
        doctor_id = db.session.scalar(
            select(Doctor.doctor_id).where(Doctor.user_id == actor.user_id)
        )
        if doctor_id is None:
            raise QueueError('Doctor profile not found.', 'NOT_FOUND', 404)
        appointment_scope = appointment_scope.join(
            Slot, Slot.slot_id == Appointment.slot_id
        ).where(Slot.doctor_id == doctor_id)

    if db.session.scalar(appointment_scope) is None:
        raise QueueError('Appointment not found.', 'NOT_FOUND', 404)

    entry = db.session.execute(
        select(Queue).where(Queue.appointment_id == appointment_id).options(*_entry_options())
    ).scalar_one_or_none()
    if entry is None:
        return None

    if role_name == 'patient':
        return patient_queue_payload(entry)
    return queue_entry_payload(entry)


def call_next(actor: User, *, clinic_date: date | None = None, now: datetime | None = None) -> Queue:
    if actor.role.role_name != 'doctor':
        raise QueueError('Only the assigned doctor may call the next patient.', 'FORBIDDEN', 403)

    policy = load_schedule_policy(current_app.config)
    now_utc = utc_now_naive(now)
    if clinic_date is None:
        clinic_date = now_utc.replace(tzinfo=timezone.utc).astimezone(policy.timezone).date()
    elif not isinstance(clinic_date, date):
        raise QueueError('date must be a valid ISO date.', 'VALIDATION_ERROR', 422)

    try:
        doctor_id = db.session.scalar(
            select(Doctor.doctor_id).where(Doctor.user_id == actor.user_id)
        )
        if doctor_id is None:
            raise QueueError('Doctor profile not found.', 'NOT_FOUND', 404)

        locked_doctor_id = db.session.execute(
            select(Doctor.doctor_id)
            .join(Doctor.user)
            .where(Doctor.doctor_id == doctor_id, User.active.is_(True))
            .with_for_update()
        ).scalar_one_or_none()
        if locked_doctor_id is None:
            raise QueueError('Active doctor not found.', 'NOT_FOUND', 404)

        active_entry = db.session.execute(
            select(Queue.queue_id)
            .where(Queue.doctor_id == doctor_id, Queue.state.in_(_ACTIVE_STATES))
            .with_for_update()
        ).scalars().first()
        if active_entry is not None:
            raise QueueError(
                'Complete or skip the current patient before calling the next.',
                'QUEUE_ACTIVE_CONFLICT',
                409,
            )

        entry = db.session.execute(
            select(Queue)
            .where(
                Queue.doctor_id == doctor_id,
                Queue.clinic_date == clinic_date,
                Queue.state == QueueState.WAITING,
            )
            .order_by(Queue.check_in_at.asc(), Queue.token_number.asc())
            .limit(1)
            .with_for_update()
        ).scalars().first()
        if entry is None:
            raise QueueError('No patients are waiting in your queue.', 'QUEUE_EMPTY', 409)

        queue_id = entry.queue_id
        previous_version = entry.version
        entry.state = QueueState.CALLED
        entry.called_at = now_utc
        entry.version += 1
        db.session.add(AuditLog(
            user_id=actor.user_id,
            action='QUEUE_PATIENT_CALLED',
            resource_type='queue',
            resource_id=queue_id,
            audit_metadata={
                'doctorId': doctor_id,
                'clinicDate': clinic_date.isoformat(),
                'tokenNumber': entry.token_number,
                'previousVersion': previous_version,
            },
        ))
        db.session.commit()
        return _reload_entry(queue_id)
    except QueueError:
        db.session.rollback()
        raise
    except IntegrityError:
        db.session.rollback()
        raise QueueError(
            'The queue could not be updated because it changed concurrently.',
            'QUEUE_TRANSITION_CONFLICT',
            409,
        ) from None


def transition_queue_entry(
    queue_id: int,
    target_state: QueueState,
    expected_version: int,
    actor: User,
    reason: str | None = None,
    now: datetime | None = None,
) -> Queue:
    role_name = actor.role.role_name
    if role_name not in ('doctor', 'receptionist'):
        raise QueueError('You may not update the queue.', 'FORBIDDEN', 403)
    if not is_positive_int(queue_id):
        raise QueueError('queue_id must be a positive integer.', 'VALIDATION_ERROR', 422)
    if not is_positive_int(expected_version, MAX_SIGNED_INT32):
        raise QueueError('expected_version must be a positive integer.', 'VALIDATION_ERROR', 422)
    if not isinstance(target_state, QueueState):
        raise QueueError('target_state must be a valid queue state.', 'VALIDATION_ERROR', 422)

    reason = _validated_reason(reason)
    if target_state in _REASON_REQUIRED_STATES and reason is None:
        raise QueueError('A reason is required for this transition.', 'VALIDATION_ERROR', 422)

    now_utc = utc_now_naive(now)

    try:
        reference = db.session.execute(
            select(Queue.queue_id, Queue.doctor_id, Queue.appointment_id)
            .where(Queue.queue_id == queue_id)
        ).one_or_none()
        if reference is None:
            raise QueueError('Queue entry not found.', 'NOT_FOUND', 404)
        _queue_id, doctor_id, appointment_id = reference

        if role_name == 'doctor':
            own_doctor_id = db.session.scalar(
                select(Doctor.doctor_id).where(Doctor.user_id == actor.user_id)
            )
            if own_doctor_id is None:
                raise QueueError('Doctor profile not found.', 'NOT_FOUND', 404)
            if own_doctor_id != doctor_id:
                raise QueueError('Doctors may only update their own queue.', 'FORBIDDEN', 403)

        locked_doctor_id = db.session.execute(
            select(Doctor.doctor_id).where(Doctor.doctor_id == doctor_id).with_for_update()
        ).scalar_one_or_none()
        if locked_doctor_id is None:
            raise QueueError('Doctor not found.', 'NOT_FOUND', 404)

        appointment = db.session.execute(
            select(Appointment).where(Appointment.appointment_id == appointment_id).with_for_update()
        ).scalar_one_or_none()
        if appointment is None:
            raise QueueError('Queue appointment not found.', 'NOT_FOUND', 404)

        entry = db.session.execute(
            select(Queue).where(Queue.queue_id == queue_id).with_for_update()
        ).scalar_one_or_none()
        if entry is None:
            raise QueueError('Queue entry not found.', 'NOT_FOUND', 404)

        if entry.version != expected_version:
            raise QueueError(
                'The queue entry changed. Refresh before trying again.',
                'VERSION_CONFLICT',
                409,
            )

        allowed_roles = TRANSITION_RULES.get((entry.state, target_state))
        if allowed_roles is None:
            raise QueueError(
                'This queue transition is not allowed.',
                'QUEUE_TRANSITION_CONFLICT',
                409,
            )
        if role_name not in allowed_roles:
            raise QueueError('You may not perform this queue transition.', 'FORBIDDEN', 403)

        next_appointment_status = _APPOINTMENT_STATUS_BY_TARGET.get(target_state)
        if next_appointment_status is not None:
            if appointment.status != _REQUIRED_APPOINTMENT_STATUS[target_state]:
                raise QueueError(
                    'The appointment is not in a state that allows this queue transition.',
                    'QUEUE_TRANSITION_CONFLICT',
                    409,
                )

        previous_version = entry.version
        previous_state = entry.state
        entry.state = target_state
        entry.version += 1

        if target_state == QueueState.SERVING:
            entry.service_start_at = now_utc
        elif target_state == QueueState.WAITING:
            entry.called_at = None
        elif target_state == QueueState.COMPLETED:
            entry.completed_at = now_utc
        elif target_state == QueueState.CANCELLED:
            db.session.execute(
                update(Notification)
                .where(
                    Notification.appointment_id == appointment.appointment_id,
                    Notification.type == NotificationType.REMINDER,
                    Notification.status == NotificationStatus.PENDING,
                )
                .values(status=NotificationStatus.SUPPRESSED)
            )

        if next_appointment_status is not None:
            appointment.status = next_appointment_status
            appointment.version += 1

        db.session.add(AuditLog(
            user_id=actor.user_id,
            action='QUEUE_STATE_CHANGED',
            resource_type='queue',
            resource_id=queue_id,
            audit_metadata={
                'doctorId': doctor_id,
                'appointmentId': appointment.appointment_id,
                'fromState': previous_state.value,
                'toState': target_state.value,
                'previousVersion': previous_version,
                **({'reason': reason} if reason is not None else {}),
            },
        ))
        db.session.commit()
        return _reload_entry(queue_id)
    except QueueError:
        db.session.rollback()
        raise
    except IntegrityError:
        db.session.rollback()
        raise QueueError(
            'The queue could not be updated because it changed concurrently.',
            'QUEUE_TRANSITION_CONFLICT',
            409,
        ) from None
