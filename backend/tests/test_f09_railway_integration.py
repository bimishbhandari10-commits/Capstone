import os
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.engine import make_url

from app import create_app, db
from app.models import (
    Appointment,
    AuditLog,
    DailyQueueCounter,
    Doctor,
    Notification,
    Queue,
    Reservation,
    Role,
    Slot,
    User,
)
from app.schedule_policy import load_schedule_policy
from app.services.arrival_service import ArrivalError, create_walk_in
from app.services.schedule_service import create_slot, delete_slot
from config import Config


RAILWAY_WRITE_OPT_IN = 'SMARTCARE_RAILWAY_TEST_WRITES'
pytestmark = pytest.mark.skipif(
    os.environ.get(RAILWAY_WRITE_OPT_IN) != 'YES',
    reason=f'Set {RAILWAY_WRITE_OPT_IN}=YES to opt into synthetic writes on the Railway application schema.',
)


def _is_railway_host(host):
    if not host:
        return False
    return host.lower().rstrip('.').endswith(('.rlwy.net', '.railway.app', '.railway.internal'))


@pytest.fixture(scope='module')
def railway_walk_in_context():
    app_url = make_url(Config.SQLALCHEMY_DATABASE_URI)
    if not _is_railway_host(app_url.host):
        pytest.fail('Railway integration test guard rejected the configured application host.')

    app = create_app(Config)
    with app.app_context():
        connected_schema = db.session.execute(text('SELECT DATABASE()')).scalar_one()
        if connected_schema != app_url.database:
            pytest.fail('Railway integration test guard rejected the connected application schema.')

        doctor = db.session.execute(
            select(Doctor)
            .join(Doctor.user)
            .where(User.active.is_(True))
            .order_by(Doctor.doctor_id)
        ).scalar_one_or_none()
        patient = db.session.execute(
            select(User)
            .join(User.role)
            .join(User.patient)
            .where(Role.role_name == 'patient', User.active.is_(True))
            .order_by(User.user_id)
        ).scalar_one_or_none()
        receptionist = db.session.execute(
            select(User)
            .join(User.role)
            .where(Role.role_name == 'receptionist', User.active.is_(True))
            .order_by(User.user_id)
        ).scalar_one_or_none()
        if doctor is None or patient is None or receptionist is None:
            pytest.skip('An active doctor, patient and receptionist are required.')

        policy = load_schedule_policy(app.config)
        slot = None
        clinic_day = None
        for day_offset in range(366):
            day = date(2036, 1, 6) + timedelta(days=day_offset)
            if day.weekday() not in policy.operating_days:
                continue
            local_start = datetime.combine(
                day,
                policy.opening_time,
                tzinfo=policy.timezone,
            ) + timedelta(minutes=policy.slot_duration_minutes * 4)
            local_end = local_start + timedelta(minutes=policy.slot_duration_minutes)
            start_utc = local_start.astimezone(timezone.utc).replace(tzinfo=None)
            end_utc = local_end.astimezone(timezone.utc).replace(tzinfo=None)
            occupied = db.session.execute(
                select(Slot.slot_id).where(
                    Slot.doctor_id == doctor.doctor_id,
                    Slot.start_at < end_utc,
                    Slot.end_at > start_utc,
                )
            ).first()
            if occupied is None:
                slot = create_slot(
                    None,
                    local_start.isoformat(),
                    local_end.isoformat(),
                    db.session.get(User, doctor.user_id),
                )
                clinic_day = day
                break
        if slot is None:
            pytest.skip('No synthetic slot window was available.')

        arrival_local = datetime.combine(clinic_day, policy.opening_time, tzinfo=policy.timezone)
        context = {
            'app': app,
            'doctor': doctor,
            'patient': patient,
            'receptionist': receptionist,
            'slot': slot,
            'clinic_day': clinic_day,
            'arrival_at': arrival_local.astimezone(timezone.utc).replace(tzinfo=None),
            'appointment_ids': [],
        }
        db.session.rollback()
        return context


def _cleanup_walk_in(context):
    app = context['app']
    with app.app_context():
        slot_id = context['slot'].slot_id
        appointment_ids = list(context['appointment_ids'])
        found = db.session.execute(
            select(Appointment.appointment_id).where(Appointment.slot_id == slot_id)
        ).scalars().all()
        for appointment_id in found:
            if appointment_id not in appointment_ids:
                appointment_ids.append(appointment_id)
        for appointment_id in appointment_ids:
            for model in (Notification, Queue, Reservation):
                rows = db.session.execute(
                    select(model).where(model.appointment_id == appointment_id)
                ).scalars().all()
                for row in rows:
                    db.session.delete(row)
            audits = db.session.execute(
                select(AuditLog).where(
                    AuditLog.resource_type == 'appointment',
                    AuditLog.resource_id == appointment_id,
                )
            ).scalars().all()
            for row in audits:
                db.session.delete(row)
            appointment = db.session.get(Appointment, appointment_id)
            if appointment is not None:
                db.session.delete(appointment)
        counters = db.session.execute(
            select(DailyQueueCounter).where(
                DailyQueueCounter.doctor_id == context['doctor'].doctor_id,
                DailyQueueCounter.clinic_date == context['clinic_day'],
            )
        ).scalars().all()
        for counter in counters:
            db.session.delete(counter)
        db.session.commit()
        slot = db.session.get(Slot, slot_id)
        if slot is not None:
            delete_slot(slot_id, db.session.get(User, context['doctor'].user_id))


def _walk_in(context, idempotency_key, patient_id=None, requested_date=None):
    app = context['app']
    with app.app_context():
        actor = db.session.get(User, context['receptionist'].user_id)
        return create_walk_in(
            context['slot'].slot_id,
            patient_id or context['patient'].patient.patient_id,
            actor,
            idempotency_key,
            requested_date=requested_date,
            now=context['arrival_at'],
        )


def test_walk_in_books_checks_in_and_rejects_conflicts(railway_walk_in_context):
    context = railway_walk_in_context
    key = str(uuid4())
    try:
        with context['app'].app_context():
            patient_actor = db.session.get(User, context['patient'].user_id)
            with pytest.raises(ArrivalError) as denied:
                create_walk_in(
                    context['slot'].slot_id,
                    context['patient'].patient.patient_id,
                    patient_actor,
                    str(uuid4()),
                    now=context['arrival_at'],
                )
            assert denied.value.code == 'FORBIDDEN'

            receptionist = db.session.get(User, context['receptionist'].user_id)
            with pytest.raises(ArrivalError) as dated:
                create_walk_in(
                    context['slot'].slot_id,
                    context['patient'].patient.patient_id,
                    receptionist,
                    str(uuid4()),
                    requested_date=context['clinic_day'] + timedelta(days=1),
                    now=context['arrival_at'],
                )
            assert dated.value.code == 'WALK_IN_DATE_CONFLICT'
            untouched = db.session.scalar(
                select(func.count()).select_from(Appointment).where(
                    Appointment.slot_id == context['slot'].slot_id
                )
            )
            assert untouched == 0

        first_appointment, first_queue, first_replayed = _walk_in(context, key)
        context['appointment_ids'].append(first_appointment.appointment_id)
        second_appointment, second_queue, second_replayed = _walk_in(context, key)

        assert first_replayed is False
        assert second_replayed is True
        assert second_appointment.appointment_id == first_appointment.appointment_id
        assert second_queue['queueId'] == first_queue['queueId']
        assert second_queue['tokenNumber'] == first_queue['tokenNumber']
        assert first_queue['tokenNumber'] >= 1
        assert first_queue['state'] == 'WAITING'

        with pytest.raises(ArrivalError) as occupied:
            _walk_in(context, str(uuid4()))
        assert occupied.value.code == 'SLOT_UNAVAILABLE'

        with context['app'].app_context():
            appointment = db.session.get(Appointment, first_appointment.appointment_id)
            assert appointment.status.value == 'CHECKED_IN'
            assert appointment.version == 2
            reservations = db.session.execute(
                select(Reservation).where(Reservation.appointment_id == appointment.appointment_id)
            ).scalars().all()
            queues = db.session.execute(
                select(Queue).where(Queue.appointment_id == appointment.appointment_id)
            ).scalars().all()
            appointment_count = db.session.scalar(
                select(func.count()).select_from(Appointment).where(
                    Appointment.slot_id == context['slot'].slot_id
                )
            )
            assert len(reservations) == 1
            assert reservations[0].slot_id == context['slot'].slot_id
            assert len(queues) == 1
            assert queues[0].token_number == first_queue['tokenNumber']
            assert appointment_count == 1
    finally:
        _cleanup_walk_in(context)
