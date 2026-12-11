from datetime import date, datetime, timedelta, timezone

from flask import current_app
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import (
    Appointment,
    AppointmentStatus,
    AuditLog,
    DailyQueueCounter,
    Doctor,
    Notification,
    NotificationStatus,
    NotificationType,
    Queue,
    QueueState,
    Slot,
    User,
)
from app.schedule_policy import load_schedule_policy
from app.validation import (
    MAX_SIGNED_INT32,
    as_utc_naive,
    is_positive_int,
    utc_now_naive,
)
from app.services.appointment_service import (
    AppointmentError,
    appointment_payload,
    book_appointment_in_transaction,
)


class ArrivalError(Exception):
    def __init__(self, message: str, code: str, status: int):
        super().__init__(message)
        self.code = code
        self.status = status


def queue_payload(queue_entry: Queue) -> dict:
    return {
        'queueId': queue_entry.queue_id,
        'appointmentId': queue_entry.appointment_id,
        'doctorId': queue_entry.doctor_id,
        'clinicDate': queue_entry.clinic_date.isoformat(),
        'tokenNumber': queue_entry.token_number,
        'state': queue_entry.state.value,
        'checkInAt': as_utc_naive(queue_entry.check_in_at).isoformat() + 'Z',
    }


def check_in_appointment(
    appointment_id: int,
    expected_version: int,
    actor: User,
    now=None,
) -> tuple[Appointment, dict, bool]:
    appointment, queue, replayed = check_in_appointment_in_transaction(
        appointment_id,
        expected_version,
        actor,
        now=now,
    )
    db.session.commit()
    return appointment, queue, replayed


def check_in_appointment_in_transaction(
    appointment_id: int,
    expected_version: int,
    actor: User,
    now=None,
    enforce_arrival_window: bool = True,
) -> tuple[Appointment, dict, bool]:
    if actor.role.role_name != 'receptionist':
        raise ArrivalError('Receptionists may only perform check-in.', 'FORBIDDEN', 403)
    if not is_positive_int(appointment_id):
        raise ArrivalError('appointment_id must be a positive integer.', 'VALIDATION_ERROR', 422)
    if not is_positive_int(expected_version, MAX_SIGNED_INT32):
        raise ArrivalError('expected_version must be a positive integer.', 'VALIDATION_ERROR', 422)

    policy = load_schedule_policy(current_app.config)
    now_utc = utc_now_naive(now)
    now_local = now_utc.replace(tzinfo=timezone.utc).astimezone(policy.timezone)

    try:
        schedule = db.session.execute(
            select(Appointment.appointment_id, Slot.slot_id, Slot.start_at, Slot.doctor_id)
            .join(Slot, Slot.slot_id == Appointment.slot_id)
            .where(Appointment.appointment_id == appointment_id)
        ).one_or_none()
        if schedule is None:
            raise ArrivalError('Appointment not found.', 'NOT_FOUND', 404)

        _appointment_id, slot_id, slot_start, doctor_id = schedule

        locked_doctor_id = db.session.execute(
            select(Doctor.doctor_id)
            .join(Doctor.user)
            .where(Doctor.doctor_id == doctor_id, User.active.is_(True))
            .with_for_update()
        ).scalar_one_or_none()
        if locked_doctor_id is None:
            raise ArrivalError('Active doctor not found.', 'NOT_FOUND', 404)

        slot = db.session.execute(
            select(Slot)
            .where(Slot.slot_id == slot_id)
            .with_for_update()
        ).scalar_one_or_none()
        if slot is None:
            raise ArrivalError('Schedule slot not found.', 'NOT_FOUND', 404)

        appointment = db.session.execute(
            select(Appointment)
            .where(Appointment.appointment_id == appointment_id)
            .with_for_update()
        ).scalar_one_or_none()
        if appointment is None:
            raise ArrivalError('Appointment not found.', 'NOT_FOUND', 404)

        existing_queue = db.session.execute(
            select(Queue)
            .where(Queue.appointment_id == appointment_id)
            .with_for_update()
        ).scalar_one_or_none()
        if existing_queue is not None:
            return appointment, queue_payload(existing_queue), True

        if appointment.slot_id != slot_id:
            raise ArrivalError(
                'Appointment has changed. Refresh before trying again.',
                'VERSION_CONFLICT',
                409,
            )
        if appointment.version != expected_version:
            raise ArrivalError(
                'Appointment has changed. Refresh before trying again.',
                'VERSION_CONFLICT',
                409,
            )
        if appointment.status != AppointmentStatus.BOOKED:
            raise ArrivalError(
                'Only booked appointments can be checked in.',
                'APPOINTMENT_CONFLICT',
                409,
            )

        slot_start_utc = as_utc_naive(slot_start)
        slot_start_local = slot_start_utc.replace(tzinfo=timezone.utc).astimezone(policy.timezone)
        if slot_start_local.date() != now_local.date():
            raise ArrivalError(
                'Check-in is only allowed on the appointment clinic date.',
                'CHECK_IN_TIME_CONFLICT',
                409,
            )

        if enforce_arrival_window:
            grace_delta = timedelta(minutes=policy.slot_duration_minutes)
            if now_utc < slot_start_utc - grace_delta or now_utc > slot_start_utc + grace_delta:
                raise ArrivalError(
                    'Check-in is outside the allowed arrival time.',
                    'CHECK_IN_TIME_CONFLICT',
                    409,
                )

        counter = db.session.execute(
            select(DailyQueueCounter)
            .where(
                DailyQueueCounter.doctor_id == doctor_id,
                DailyQueueCounter.clinic_date == slot_start_local.date(),
            )
            .with_for_update()
        ).scalar_one_or_none()
        next_token = (
            1
            if counter is None or not is_positive_int(counter.next_token, MAX_SIGNED_INT32)
            else counter.next_token
        )
        if counter is None:
            counter = DailyQueueCounter(
                doctor_id=doctor_id,
                clinic_date=slot_start_local.date(),
                next_token=next_token + 1,
            )
            db.session.add(counter)
        else:
            counter.next_token = next_token + 1

        previous_version = appointment.version
        queue_entry = Queue(
            appointment_id=appointment.appointment_id,
            doctor_id=doctor_id,
            clinic_date=slot_start_local.date(),
            token_number=next_token,
            state=QueueState.WAITING,
            check_in_at=now_utc,
        )
        db.session.add(queue_entry)
        appointment.status = AppointmentStatus.CHECKED_IN
        appointment.version += 1
        db.session.execute(
            update(Notification)
            .where(
                Notification.appointment_id == appointment.appointment_id,
                Notification.type == NotificationType.REMINDER,
                Notification.status == NotificationStatus.PENDING,
            )
            .values(status=NotificationStatus.SUPPRESSED)
        )
        audit_entry = AuditLog(
            user_id=actor.user_id,
            action='APPOINTMENT_CHECKED_IN',
            resource_type='appointment',
            resource_id=appointment.appointment_id,
            audit_metadata={
                'queueId': None,
                'doctorId': doctor_id,
                'clinicDate': slot_start_local.date().isoformat(),
                'tokenNumber': next_token,
                'previousVersion': previous_version,
            },
        )
        db.session.add(audit_entry)
        db.session.flush()
        audit_entry.audit_metadata = {
            **audit_entry.audit_metadata,
            'queueId': queue_entry.queue_id,
        }
        return appointment, queue_payload(queue_entry), False
    except ArrivalError:
        db.session.rollback()
        raise
    except IntegrityError:
        db.session.rollback()
        raise ArrivalError(
            'The appointment could not be checked in because it changed concurrently.',
            'APPOINTMENT_CONFLICT',
            409,
        )


def create_walk_in(
    slot_id: int,
    patient_id: int,
    actor: User,
    idempotency_key: str,
    requested_date: date | None = None,
    now: datetime | None = None,
) -> tuple[Appointment, dict, bool]:
    if actor.role.role_name != 'receptionist':
        raise ArrivalError('Receptionists may only register walk-in patients.', 'FORBIDDEN', 403)
    if not is_positive_int(slot_id):
        raise ArrivalError('slot_id must be a positive integer.', 'VALIDATION_ERROR', 422)
    if not is_positive_int(patient_id):
        raise ArrivalError('patient_id must be a positive integer.', 'VALIDATION_ERROR', 422)

    try:
        now = utc_now_naive(now)
        policy = load_schedule_policy(current_app.config)
        now_local = now.replace(tzinfo=timezone.utc).astimezone(policy.timezone)
        if requested_date is not None and requested_date != now_local.date():
            raise ArrivalError(
                'Walk-in appointments must use the current clinic date.',
                'WALK_IN_DATE_CONFLICT',
                409,
            )

        appointment, booking_replayed = book_appointment_in_transaction(
            slot_id,
            patient_id,
            actor,
            idempotency_key,
            commit=False,
            now=now,
            operation='walk-in',
        )

        slot_start = as_utc_naive(appointment.slot.start_at)
        slot_local = slot_start.replace(tzinfo=timezone.utc).astimezone(policy.timezone)
        if slot_local.date() != now_local.date():
            raise ArrivalError(
                'Walk-in appointments must use the current clinic date.',
                'WALK_IN_DATE_CONFLICT',
                409,
            )

        appointment, queue, check_in_replayed = check_in_appointment_in_transaction(
            appointment.appointment_id,
            appointment.version,
            actor,
            now=now,
            enforce_arrival_window=False,
        )
        replayed = booking_replayed or check_in_replayed
        if not replayed:
            db.session.add(AuditLog(
                user_id=actor.user_id,
                action='WALK_IN_CREATED',
                resource_type='appointment',
                resource_id=appointment.appointment_id,
                audit_metadata={
                    'slotId': slot_id,
                    'patientId': patient_id,
                    'queueId': queue['queueId'],
                    'tokenNumber': queue['tokenNumber'],
                },
            ))
        db.session.commit()
        return appointment, queue, replayed
    except ArrivalError:
        db.session.rollback()
        raise
    except AppointmentError as error:
        db.session.rollback()
        raise ArrivalError(str(error), error.code, error.status) from None


def mark_no_show(
    appointment_id: int,
    expected_version: int,
    actor: User,
    now: datetime | None = None,
) -> Appointment:
    if actor.role.role_name != 'receptionist':
        raise ArrivalError('Receptionists may only record no-shows.', 'FORBIDDEN', 403)
    if not is_positive_int(appointment_id):
        raise ArrivalError('appointment_id must be a positive integer.', 'VALIDATION_ERROR', 422)
    if not is_positive_int(expected_version, MAX_SIGNED_INT32):
        raise ArrivalError('expected_version must be a positive integer.', 'VALIDATION_ERROR', 422)

    policy = load_schedule_policy(current_app.config)
    now_utc = utc_now_naive(now)

    try:
        schedule = db.session.execute(
            select(Appointment.appointment_id, Slot.slot_id, Slot.start_at, Slot.doctor_id)
            .join(Slot, Slot.slot_id == Appointment.slot_id)
            .where(Appointment.appointment_id == appointment_id)
        ).one_or_none()
        if schedule is None:
            raise ArrivalError('Appointment not found.', 'NOT_FOUND', 404)

        _appointment_id, slot_id, slot_start, doctor_id = schedule

        locked_doctor_id = db.session.execute(
            select(Doctor.doctor_id)
            .join(Doctor.user)
            .where(Doctor.doctor_id == doctor_id, User.active.is_(True))
            .with_for_update()
        ).scalar_one_or_none()
        if locked_doctor_id is None:
            raise ArrivalError('Active doctor not found.', 'NOT_FOUND', 404)

        slot = db.session.execute(
            select(Slot)
            .where(Slot.slot_id == slot_id)
            .with_for_update()
        ).scalar_one_or_none()
        if slot is None:
            raise ArrivalError('Schedule slot not found.', 'NOT_FOUND', 404)

        appointment = db.session.execute(
            select(Appointment)
            .where(Appointment.appointment_id == appointment_id)
            .with_for_update()
        ).scalar_one_or_none()
        if appointment is None:
            raise ArrivalError('Appointment not found.', 'NOT_FOUND', 404)

        if appointment.slot_id != slot_id:
            raise ArrivalError(
                'Appointment has changed. Refresh before trying again.',
                'VERSION_CONFLICT',
                409,
            )
        if appointment.version != expected_version:
            raise ArrivalError(
                'Appointment has changed. Refresh before trying again.',
                'VERSION_CONFLICT',
                409,
            )
        if appointment.status != AppointmentStatus.BOOKED:
            raise ArrivalError(
                'Only booked appointments can be marked as no-show.',
                'APPOINTMENT_CONFLICT',
                409,
            )

        existing_queue_id = db.session.execute(
            select(Queue.queue_id).where(Queue.appointment_id == appointment_id)
        ).scalar_one_or_none()
        if existing_queue_id is not None:
            raise ArrivalError(
                'A checked-in appointment cannot be marked as no-show.',
                'APPOINTMENT_CONFLICT',
                409,
            )

        slot_start_utc = as_utc_naive(slot_start)
        grace_delta = timedelta(minutes=policy.slot_duration_minutes)
        if now_utc <= slot_start_utc + grace_delta:
            raise ArrivalError(
                'No-show can only be recorded after the arrival grace period.',
                'NO_SHOW_TIME_CONFLICT',
                409,
            )

        previous_version = appointment.version
        appointment.status = AppointmentStatus.NO_SHOW
        appointment.version += 1
        db.session.execute(
            update(Notification)
            .where(
                Notification.appointment_id == appointment.appointment_id,
                Notification.type == NotificationType.REMINDER,
                Notification.status == NotificationStatus.PENDING,
            )
            .values(status=NotificationStatus.SUPPRESSED)
        )
        db.session.add(AuditLog(
            user_id=actor.user_id,
            action='APPOINTMENT_NO_SHOW',
            resource_type='appointment',
            resource_id=appointment.appointment_id,
            audit_metadata={
                'slotId': slot_id,
                'previousVersion': previous_version,
            },
        ))
        db.session.commit()
        return appointment
    except ArrivalError:
        db.session.rollback()
        raise
    except IntegrityError:
        db.session.rollback()
        raise ArrivalError(
            'The appointment could not be marked as no-show because it changed concurrently.',
            'APPOINTMENT_CONFLICT',
            409,
        ) from None
