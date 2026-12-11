import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import func, select, text, update
from sqlalchemy.engine import make_url

from app import create_app, db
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
    Role,
    Slot,
    User,
)
from app.schedule_policy import load_schedule_policy
from app.security import hash_token
from app.services.appointment_service import (
    AppointmentError,
    appointment_payload,
    book_appointment,
    cancel_appointment,
    get_appointment,
    list_appointments,
    reschedule_appointment,
)
from app.services.schedule_service import ScheduleError, create_slot, delete_slot
from config import Config


RAILWAY_WRITE_OPT_IN = 'SMARTCARE_RAILWAY_TEST_WRITES'
pytestmark = pytest.mark.skipif(
    os.environ.get(RAILWAY_WRITE_OPT_IN) != 'YES',
    reason=f'Set {RAILWAY_WRITE_OPT_IN}=YES to opt into synthetic writes on the Railway application schema.',
)


def _is_railway_host(host: str | None) -> bool:
    if not host:
        return False
    normalized = host.lower().rstrip('.')
    return normalized.endswith(('.rlwy.net', '.railway.app', '.railway.internal'))


def _find_future_windows(doctor_id: int, policy):
    first_date = date(2035, 1, 1)
    last_date = date(2040, 1, 1)
    utc_timezone = timezone.utc
    first_utc = datetime.combine(first_date, time.min, tzinfo=policy.timezone).astimezone(utc_timezone)
    last_utc = datetime.combine(last_date, time.min, tzinfo=policy.timezone).astimezone(utc_timezone)
    existing = db.session.execute(
        select(Slot.start_at, Slot.end_at).where(
            Slot.doctor_id == doctor_id,
            Slot.start_at >= first_utc.replace(tzinfo=None),
            Slot.start_at < last_utc.replace(tzinfo=None),
        )
    ).all()
    occupied = [(start, end) for start, end in existing]
    duration = timedelta(minutes=policy.slot_duration_minutes)
    opening_minutes = policy.opening_time.hour * 60 + policy.opening_time.minute
    closing_minutes = policy.closing_time.hour * 60 + policy.closing_time.minute
    windows = []

    day = first_date
    while day < last_date and len(windows) < 3:
        if day.weekday() in policy.operating_days:
            start_minutes = opening_minutes
            while (
                start_minutes + policy.slot_duration_minutes <= closing_minutes
                and len(windows) < 3
            ):
                local_start = datetime.combine(
                    day,
                    time(start_minutes // 60, start_minutes % 60),
                    tzinfo=policy.timezone,
                )
                local_end = local_start + duration
                start_utc = local_start.astimezone(utc_timezone).replace(tzinfo=None)
                end_utc = local_end.astimezone(utc_timezone).replace(tzinfo=None)
                if all(
                    start_utc >= occupied_end or end_utc <= occupied_start
                    for occupied_start, occupied_end in occupied
                ):
                    windows.append((local_start.isoformat(), local_end.isoformat()))
                    occupied.append((start_utc, end_utc))
                start_minutes += policy.slot_duration_minutes
        day += timedelta(days=1)

    return windows


@pytest.fixture(scope='module')
def railway_booking_context():
    app_url = make_url(Config.SQLALCHEMY_DATABASE_URI)
    if not _is_railway_host(app_url.host):
        pytest.fail('Railway integration test guard rejected the configured application host.')

    app = create_app(Config)
    with app.app_context():
        connected_schema = db.session.execute(text('SELECT DATABASE()')).scalar_one()
        if connected_schema != app_url.database:
            pytest.fail('Railway integration test guard rejected the connected application schema.')

        doctors = db.session.execute(
            select(Doctor.doctor_id, Doctor.user_id)
            .join(Doctor.user)
            .where(User.active.is_(True))
            .order_by(Doctor.doctor_id)
        ).all()
        patients = db.session.execute(
            select(Patient.patient_id, Patient.user_id)
            .join(Patient.user)
            .where(User.active.is_(True))
            .order_by(Patient.patient_id)
        ).all()
        receptionist_user_id = db.session.execute(
            select(User.user_id)
            .join(User.role)
            .where(Role.role_name == 'receptionist', User.active.is_(True))
            .order_by(User.user_id)
        ).scalars().first()
        if not doctors or len(patients) < 2:
            pytest.skip('One active doctor and two active patients are required.')

        doctor_id, doctor_user_id = doctors[0]
        policy = load_schedule_policy(app.config)
        windows = _find_future_windows(doctor_id, policy)
        if len(windows) < 3:
            pytest.skip('No three unoccupied synthetic booking windows were found.')
        db.session.rollback()
        return {
            'app': app,
            'doctor_id': doctor_id,
            'doctor_user_id': doctor_user_id,
            'doctors': [(item.doctor_id, item.user_id) for item in doctors],
            'patients': [(item[0], item[1]) for item in patients],
            'receptionist_user_id': receptionist_user_id,
            'windows': windows,
        }


def _cleanup_booking_rows(context, slot_ids):
    app = context['app']
    with app.app_context():
        db.session.rollback()
        appointment_ids = db.session.execute(
            select(Appointment.appointment_id).where(Appointment.slot_id.in_(slot_ids))
        ).scalars().all()
        if appointment_ids:
            cleanup_statements = (
                select(Notification).where(
                    Notification.appointment_id.in_(appointment_ids)
                ),
                select(Reservation).where(
                    Reservation.appointment_id.in_(appointment_ids)
                ),
                select(AuditLog).where(
                    AuditLog.resource_type == 'appointment',
                    AuditLog.action.in_([
                        'APPOINTMENT_BOOKED',
                        'APPOINTMENT_CANCELLED',
                        'APPOINTMENT_RESCHEDULED',
                    ]),
                    AuditLog.resource_id.in_(appointment_ids),
                ),
            )
            for statement in cleanup_statements:
                for row in db.session.execute(statement).scalars().all():
                    db.session.delete(row)
            appointments = db.session.execute(
                select(Appointment).where(Appointment.appointment_id.in_(appointment_ids))
            ).scalars().all()
            for appointment in appointments:
                db.session.delete(appointment)
            db.session.commit()

        for slot_id in slot_ids:
            slot = db.session.get(Slot, slot_id)
            if slot is not None:
                doctor_actor = slot.doctor.user
                delete_slot(slot_id, doctor_actor)


def _create_test_slots(context, window_indexes):
    slot_ids = []
    with context['app'].app_context():
        doctor_actor = db.session.get(User, context['doctor_user_id'])
        for index in window_indexes:
            start_at, end_at = context['windows'][index]
            slot_ids.append(create_slot(None, start_at, end_at, doctor_actor).slot_id)
    return slot_ids


def _create_cross_doctor_slots(context):
    doctors = context['doctors'][:2]
    if len(doctors) < 2:
        return None

    slot_ids = []
    with context['app'].app_context():
        policy = load_schedule_policy(context['app'].config)
        doctor_windows = {
            doctor_id: _find_future_windows(doctor_id, policy)
            for doctor_id, _ in doctors
        }
        if any(len(windows) < 2 for windows in doctor_windows.values()):
            db.session.rollback()
            return None

        for doctor_id, user_id in doctors:
            doctor_actor = db.session.get(User, user_id)
            for start_at, end_at in doctor_windows[doctor_id][:2]:
                slot = create_slot(None, start_at, end_at, doctor_actor)
                slot_ids.append(slot.slot_id)
    return slot_ids


def test_railway_booking_idempotency_events_and_ownership(railway_booking_context):
    context = railway_booking_context
    app = context['app']
    patient_id, patient_user_id = context['patients'][0]
    other_patient_id, other_patient_user_id = context['patients'][1]
    receptionist_user_id = context['receptionist_user_id']
    if receptionist_user_id is None:
        pytest.skip('No active receptionist is available for receptionist booking coverage.')

    slot_ids = _create_test_slots(context, [0, 1])
    key = f'f05-{uuid4().hex}'
    try:
        with app.app_context():
            patient_actor = db.session.get(User, patient_user_id)
            appointment, replayed = book_appointment(slot_ids[0], None, patient_actor, key)
            appointment_id = appointment.appointment_id
            assert replayed is False

            replay, was_replayed = book_appointment(slot_ids[0], None, patient_actor, key)
            assert was_replayed is True
            assert replay.appointment_id == appointment_id

            with pytest.raises(AppointmentError) as changed_payload:
                book_appointment(slot_ids[1], None, patient_actor, key)
            assert changed_payload.value.code == 'IDEMPOTENCY_CONFLICT'

            notifications = db.session.execute(
                select(Notification).where(Notification.appointment_id == appointment_id)
            ).scalars().all()
            assert len(notifications) == 2
            assert {item.type.value for item in notifications} == {'CONFIRMATION', 'REMINDER'}
            assert next(item for item in notifications if item.type.value == 'CONFIRMATION').status.value == 'DELIVERED'
            assert next(item for item in notifications if item.type.value == 'REMINDER').status.value == 'PENDING'

            assert appointment_payload(appointment, patient_actor).get('patient') is None
            patient_appointments, _ = list_appointments(patient_actor)
            assert any(item.appointment_id == appointment_id for item in patient_appointments)
            assert get_appointment(appointment_id, patient_actor).appointment_id == appointment_id

            other_patient = db.session.get(User, other_patient_user_id)
            with pytest.raises(AppointmentError) as ownership_error:
                get_appointment(appointment_id, other_patient)
            assert ownership_error.value.code == 'NOT_FOUND'

            receptionist = db.session.get(User, receptionist_user_id)
            receptionist_appointments, _ = list_appointments(
                receptionist,
                patient_id=patient_id,
            )
            receptionist_appointment = next(
                item for item in receptionist_appointments
                if item.appointment_id == appointment_id
            )
            assert appointment_payload(receptionist_appointment, receptionist)['patient']['patientId'] == patient_id
            assert get_appointment(appointment_id, receptionist).appointment_id == appointment_id

            doctor_actor = db.session.get(User, context['doctor_user_id'])
            doctor_appointments, _ = list_appointments(doctor_actor)
            assert any(item.appointment_id == appointment_id for item in doctor_appointments)
            assert appointment_payload(appointment, doctor_actor)['patient']['patientId'] == patient_id

            staff_payload = appointment_payload(appointment, receptionist)
            assert staff_payload['patient']['patientId'] == patient_id
            assert isinstance(staff_payload['patient']['name'], str)
            audit = db.session.execute(
                select(AuditLog).where(
                    AuditLog.user_id == patient_user_id,
                    AuditLog.resource_id == appointment_id,
                    AuditLog.action == 'APPOINTMENT_BOOKED',
                    AuditLog.audit_metadata['idempotencyKeyHash'].as_string() == hash_token(key),
                )
            ).scalar_one()
            assert audit.audit_metadata['payloadFingerprint']
            assert audit.audit_metadata.get('idempotencyKey') is None

            reception_slot = create_slot(
                None,
                context['windows'][2][0],
                context['windows'][2][1],
                db.session.get(User, context['doctor_user_id']),
            )
            slot_ids.append(reception_slot.slot_id)
            reception_booking, reception_replayed = book_appointment(
                reception_slot.slot_id,
                other_patient_id,
                receptionist,
                f'f05-{uuid4().hex}',
            )
            assert reception_replayed is False
            assert reception_booking.patient_id == other_patient_id
    finally:
        _cleanup_booking_rows(context, slot_ids)


def test_railway_cancellation_releases_slot_and_suppresses_reminder(railway_booking_context):
    context = railway_booking_context
    app = context['app']
    patient_id, patient_user_id = context['patients'][0]
    other_patient_user_id = context['patients'][1][1]
    slot_ids = _create_test_slots(context, [0])

    try:
        with app.app_context():
            patient_actor = db.session.get(User, patient_user_id)
            appointment, replayed = book_appointment(
                slot_ids[0],
                None,
                patient_actor,
                f'f06-cancel-{uuid4().hex}',
            )
            appointment_id = appointment.appointment_id
            initial_version = appointment.version
            assert replayed is False

            other_patient = db.session.get(User, other_patient_user_id)
            with pytest.raises(AppointmentError) as ownership_error:
                cancel_appointment(appointment_id, initial_version, other_patient)
            assert ownership_error.value.code == 'NOT_FOUND'

            doctor_actor = db.session.get(User, context['doctor_user_id'])
            with pytest.raises(AppointmentError) as role_error:
                cancel_appointment(appointment_id, initial_version, doctor_actor)
            assert role_error.value.code == 'FORBIDDEN'

            with pytest.raises(AppointmentError) as stale_version:
                cancel_appointment(appointment_id, initial_version + 1, patient_actor)
            assert stale_version.value.code == 'VERSION_CONFLICT'

            cancelled = cancel_appointment(
                appointment_id,
                initial_version,
                patient_actor,
                'Patient requested cancellation',
            )
            assert cancelled.status == AppointmentStatus.CANCELLED
            assert cancelled.version == initial_version + 1
            assert db.session.get(Reservation, slot_ids[0]) is None

            retained = get_appointment(appointment_id, patient_actor)
            assert retained.status == AppointmentStatus.CANCELLED
            assert retained.patient_id == patient_id

            notifications = db.session.execute(
                select(Notification).where(Notification.appointment_id == appointment_id)
            ).scalars().all()
            notification_statuses = {
                notification.type: notification.status for notification in notifications
            }
            assert notification_statuses == {
                NotificationType.CONFIRMATION: NotificationStatus.DELIVERED,
                NotificationType.REMINDER: NotificationStatus.SUPPRESSED,
            }

            audit = db.session.execute(
                select(AuditLog).where(
                    AuditLog.action == 'APPOINTMENT_CANCELLED',
                    AuditLog.resource_type == 'appointment',
                    AuditLog.resource_id == appointment_id,
                )
            ).scalar_one()
            assert audit.audit_metadata == {
                'slotId': slot_ids[0],
                'previousVersion': 1,
                'reason': 'Patient requested cancellation',
            }

            with pytest.raises(AppointmentError) as repeat_cancellation:
                cancel_appointment(appointment_id, cancelled.version, patient_actor)
            assert repeat_cancellation.value.code == 'APPOINTMENT_CONFLICT'
    finally:
        _cleanup_booking_rows(context, slot_ids)


def test_railway_receptionist_can_cancel_for_a_patient(railway_booking_context):
    context = railway_booking_context
    receptionist_user_id = context['receptionist_user_id']
    if receptionist_user_id is None:
        pytest.skip('No active receptionist is available for cancellation coverage.')

    app = context['app']
    patient_user_id = context['patients'][0][1]
    slot_ids = _create_test_slots(context, [0])

    try:
        with app.app_context():
            patient_actor = db.session.get(User, patient_user_id)
            appointment, _ = book_appointment(
                slot_ids[0],
                None,
                patient_actor,
                f'f06-reception-cancel-{uuid4().hex}',
            )
            receptionist = db.session.get(User, receptionist_user_id)
            cancelled = cancel_appointment(
                appointment.appointment_id,
                appointment.version,
                receptionist,
            )

            assert cancelled.status == AppointmentStatus.CANCELLED
            assert db.session.get(Reservation, slot_ids[0]) is None
    finally:
        _cleanup_booking_rows(context, slot_ids)


def test_railway_cancellation_rejects_past_and_checked_in_appointments(railway_booking_context):
    context = railway_booking_context
    app = context['app']
    patient_user_id = context['patients'][0][1]
    slot_ids = _create_test_slots(context, [0, 1])

    try:
        with app.app_context():
            patient_actor = db.session.get(User, patient_user_id)
            past_appointment, _ = book_appointment(
                slot_ids[0],
                None,
                patient_actor,
                f'f06-past-cancel-{uuid4().hex}',
            )
            future_start = db.session.get(Slot, slot_ids[0]).start_at
            db.session.execute(
                update(Slot)
                .where(Slot.slot_id == slot_ids[0])
                .values(start_at=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=1))
            )
            db.session.commit()
            with pytest.raises(AppointmentError) as past_error:
                cancel_appointment(
                    past_appointment.appointment_id,
                    past_appointment.version,
                    patient_actor,
                )
            assert past_error.value.code == 'APPOINTMENT_CONFLICT'
            db.session.execute(
                update(Slot)
                .where(Slot.slot_id == slot_ids[0])
                .values(start_at=future_start)
            )
            db.session.commit()

            checked_in_appointment, _ = book_appointment(
                slot_ids[1],
                None,
                patient_actor,
                f'f06-checked-in-cancel-{uuid4().hex}',
            )
            checked_in_appointment.status = AppointmentStatus.CHECKED_IN
            db.session.commit()
            with pytest.raises(AppointmentError) as checked_in_error:
                cancel_appointment(
                    checked_in_appointment.appointment_id,
                    checked_in_appointment.version,
                    patient_actor,
                )
            assert checked_in_error.value.code == 'APPOINTMENT_CONFLICT'
    finally:
        _cleanup_booking_rows(context, slot_ids)


def test_railway_reschedule_replaces_reservation_and_notifications(railway_booking_context):
    context = railway_booking_context
    app = context['app']
    patient_user_id = context['patients'][0][1]
    other_patient_user_id = context['patients'][1][1]
    slot_ids = _create_test_slots(context, [0, 1, 2])

    try:
        with app.app_context():
            patient_actor = db.session.get(User, patient_user_id)
            appointment, _ = book_appointment(
                slot_ids[0],
                None,
                patient_actor,
                f'f07-reschedule-{uuid4().hex}',
            )
            appointment_id = appointment.appointment_id
            initial_version = appointment.version

            other_patient = db.session.get(User, other_patient_user_id)
            with pytest.raises(AppointmentError) as ownership_error:
                reschedule_appointment(
                    appointment_id,
                    slot_ids[1],
                    initial_version,
                    other_patient,
                )
            assert ownership_error.value.code == 'NOT_FOUND'

            doctor_actor = db.session.get(User, context['doctor_user_id'])
            with pytest.raises(AppointmentError) as role_error:
                reschedule_appointment(
                    appointment_id,
                    slot_ids[1],
                    initial_version,
                    doctor_actor,
                )
            assert role_error.value.code == 'FORBIDDEN'

            with pytest.raises(AppointmentError) as stale_version:
                reschedule_appointment(
                    appointment_id,
                    slot_ids[1],
                    initial_version + 1,
                    patient_actor,
                )
            assert stale_version.value.code == 'VERSION_CONFLICT'

            occupied_appointment, _ = book_appointment(
                slot_ids[2],
                None,
                other_patient,
                f'f07-occupied-target-{uuid4().hex}',
            )
            with pytest.raises(AppointmentError) as occupied_slot:
                reschedule_appointment(
                    appointment_id,
                    slot_ids[2],
                    initial_version,
                    patient_actor,
                )
            assert occupied_slot.value.code == 'SLOT_UNAVAILABLE'
            assert db.session.get(Reservation, slot_ids[0]).appointment_id == appointment_id
            assert db.session.get(Reservation, slot_ids[1]) is None
            previous_notifications = db.session.execute(
                select(Notification).where(Notification.appointment_id == appointment_id)
            ).scalars().all()
            assert len(previous_notifications) == 2
            assert {
                notification.type: notification.status
                for notification in previous_notifications
            } == {
                NotificationType.CONFIRMATION: NotificationStatus.DELIVERED,
                NotificationType.REMINDER: NotificationStatus.PENDING,
            }

            rescheduled = reschedule_appointment(
                appointment_id,
                slot_ids[1],
                initial_version,
                patient_actor,
            )
            assert rescheduled.slot_id == slot_ids[1]
            assert rescheduled.status == AppointmentStatus.BOOKED
            assert rescheduled.version == initial_version + 1
            assert db.session.get(Reservation, slot_ids[0]) is None
            assert db.session.get(Reservation, slot_ids[1]).appointment_id == appointment_id
            assert get_appointment(appointment_id, patient_actor).slot_id == slot_ids[1]
            assert appointment_payload(rescheduled, patient_actor)['slotId'] == slot_ids[1]

            notifications = db.session.execute(
                select(Notification).where(Notification.appointment_id == appointment_id)
            ).scalars().all()
            events_by_key = {notification.event_key: notification for notification in notifications}
            assert len(events_by_key) == 4
            assert events_by_key[
                f'appointment:{appointment_id}:confirmation:v1'
            ].status == NotificationStatus.DELIVERED
            assert events_by_key[
                f'appointment:{appointment_id}:reminder:v1'
            ].status == NotificationStatus.SUPPRESSED
            assert events_by_key[
                f'appointment:{appointment_id}:reschedule:v2:confirmation'
            ].status == NotificationStatus.DELIVERED
            assert events_by_key[
                f'appointment:{appointment_id}:reschedule:v2:reminder'
            ].status == NotificationStatus.PENDING

            audit = db.session.execute(
                select(AuditLog).where(
                    AuditLog.action == 'APPOINTMENT_RESCHEDULED',
                    AuditLog.resource_type == 'appointment',
                    AuditLog.resource_id == appointment_id,
                )
            ).scalar_one()
            assert audit.audit_metadata == {
                'oldSlotId': slot_ids[0],
                'newSlotId': slot_ids[1],
                'previousVersion': initial_version,
            }

            occupied_appointment.status = AppointmentStatus.CHECKED_IN
            db.session.commit()
            with pytest.raises(AppointmentError) as checked_in_error:
                reschedule_appointment(
                    occupied_appointment.appointment_id,
                    slot_ids[0],
                    occupied_appointment.version,
                    other_patient,
                )
            assert checked_in_error.value.code == 'APPOINTMENT_CONFLICT'
    finally:
        _cleanup_booking_rows(context, slot_ids)


def test_railway_receptionist_can_reschedule_for_a_patient(railway_booking_context):
    context = railway_booking_context
    receptionist_user_id = context['receptionist_user_id']
    if receptionist_user_id is None:
        pytest.skip('No active receptionist is available for rescheduling coverage.')

    app = context['app']
    patient_user_id = context['patients'][0][1]
    slot_ids = _create_test_slots(context, [0, 1])

    try:
        with app.app_context():
            patient_actor = db.session.get(User, patient_user_id)
            appointment, _ = book_appointment(
                slot_ids[0],
                None,
                patient_actor,
                f'f07-reception-reschedule-{uuid4().hex}',
            )
            receptionist = db.session.get(User, receptionist_user_id)
            rescheduled = reschedule_appointment(
                appointment.appointment_id,
                slot_ids[1],
                appointment.version,
                receptionist,
            )

            assert rescheduled.slot_id == slot_ids[1]
            assert rescheduled.patient_id == context['patients'][0][0]
            assert db.session.get(Reservation, slot_ids[0]) is None
            assert db.session.get(Reservation, slot_ids[1]).appointment_id == appointment.appointment_id
    finally:
        _cleanup_booking_rows(context, slot_ids)


def test_railway_cross_doctor_reschedules_lock_in_sorted_order(railway_booking_context):
    context = railway_booking_context
    slot_ids = _create_cross_doctor_slots(context)
    if slot_ids is None:
        pytest.skip('Two active doctors with two available synthetic slots each are required.')

    app = context['app']
    patient_a_user_id = context['patients'][0][1]
    patient_b_user_id = context['patients'][1][1]
    appointment_ids = []

    try:
        with app.app_context():
            patient_a = db.session.get(User, patient_a_user_id)
            patient_b = db.session.get(User, patient_b_user_id)
            appointment_a, _ = book_appointment(
                slot_ids[0],
                None,
                patient_a,
                f'f07-cross-a-{uuid4().hex}',
            )
            appointment_b, _ = book_appointment(
                slot_ids[2],
                None,
                patient_b,
                f'f07-cross-b-{uuid4().hex}',
            )
            appointment_ids.extend([appointment_a.appointment_id, appointment_b.appointment_id])
            appointment_versions = {
                appointment_a.appointment_id: appointment_a.version,
                appointment_b.appointment_id: appointment_b.version,
            }

        def reschedule_concurrently(appointment_id, user_id, target_slot_id):
            with app.app_context():
                actor = db.session.get(User, user_id)
                updated = reschedule_appointment(
                    appointment_id,
                    target_slot_id,
                    appointment_versions[appointment_id],
                    actor,
                )
                return updated.appointment_id, updated.slot_id

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(
                lambda parameters: reschedule_concurrently(*parameters),
                [
                    (appointment_ids[0], patient_a_user_id, slot_ids[3]),
                    (appointment_ids[1], patient_b_user_id, slot_ids[1]),
                ],
            ))

        assert results == [
            (appointment_ids[0], slot_ids[3]),
            (appointment_ids[1], slot_ids[1]),
        ]
    finally:
        _cleanup_booking_rows(context, slot_ids)


def test_railway_concurrent_booking_creates_one_reservation(railway_booking_context):
    context = railway_booking_context
    app = context['app']
    slot_id = _create_test_slots(context, [0])[0]
    patient_user_id = context['patients'][0][1]

    def book_concurrently():
        with app.app_context():
            actor = db.session.get(User, patient_user_id)
            try:
                appointment, replayed = book_appointment(
                    slot_id,
                    None,
                    actor,
                    f'f05-race-{uuid4().hex}',
                )
                return 'created', appointment.appointment_id, replayed
            except AppointmentError as error:
                return error.code, None, False

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            outcomes = list(executor.map(lambda _: book_concurrently(), range(2)))
        assert [outcome[0] for outcome in outcomes].count('created') == 1
        assert [outcome[0] for outcome in outcomes].count('SLOT_UNAVAILABLE') == 1

        with app.app_context():
            assert db.session.scalar(
                select(func.count()).select_from(Appointment).where(Appointment.slot_id == slot_id)
            ) == 1
            assert db.session.get(Reservation, slot_id) is not None
    finally:
        _cleanup_booking_rows(context, [slot_id])


def test_railway_booking_event_failure_leaves_no_rows(railway_booking_context, monkeypatch):
    context = railway_booking_context
    app = context['app']
    slot_id = _create_test_slots(context, [0])[0]
    patient_user_id = context['patients'][0][1]

    def fail_before_commit(*args, **kwargs):
        raise RuntimeError('Synthetic notification-event failure.')

    try:
        with app.app_context():
            actor = db.session.get(User, patient_user_id)
            monkeypatch.setattr(
                'app.services.appointment_service.create_booking_notification_events',
                fail_before_commit,
            )
            with pytest.raises(RuntimeError, match='Synthetic notification-event failure'):
                book_appointment(slot_id, None, actor, f'f05-fail-{uuid4().hex}')
            db.session.rollback()
            assert db.session.scalar(
                select(func.count()).select_from(Appointment).where(Appointment.slot_id == slot_id)
            ) == 0
            assert db.session.get(Reservation, slot_id) is None
            assert db.session.scalar(
                select(func.count()).select_from(Notification).join(Appointment)
                .where(Appointment.slot_id == slot_id)
            ) == 0
            assert db.session.scalar(
                select(func.count()).select_from(AuditLog)
                .where(AuditLog.resource_id.in_(
                    select(Appointment.appointment_id).where(Appointment.slot_id == slot_id)
                ))
            ) == 0
    finally:
        _cleanup_booking_rows(context, [slot_id])
