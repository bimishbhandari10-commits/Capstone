import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import select, text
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
from app.services.appointment_service import book_appointment, validate_idempotency_key
from app.services.arrival_service import check_in_appointment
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
def railway_check_in_context():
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
        for day_offset in range(366):
            day = date(2035, 1, 1) + timedelta(days=day_offset)
            if day.weekday() not in policy.operating_days:
                continue
            local_start = datetime.combine(
                day,
                time(policy.opening_time.hour, policy.opening_time.minute),
                tzinfo=policy.timezone,
            )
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
                break
        if slot is None:
            pytest.skip('No synthetic slot window was available.')

        appointment, _replayed = book_appointment(
            slot.slot_id,
            patient.patient.patient_id,
            receptionist,
            validate_idempotency_key(str(uuid4())),
        )
        db.session.commit()
        context = {
            'app': app,
            'doctor': doctor,
            'patient': patient,
            'receptionist': receptionist,
            'slot': slot,
            'appointment': appointment,
        }
        db.session.rollback()
        return context


def _cleanup_check_in(context):
    app = context['app']
    with app.app_context():
        appointment_id = context['appointment'].appointment_id
        slot_id = context['slot'].slot_id
        for model in (
            Notification,
            Queue,
            Reservation,
            AuditLog,
            DailyQueueCounter,
            Appointment,
        ):
            if model is AuditLog:
                rows = db.session.execute(
                    select(model).where(
                        model.resource_type == 'appointment',
                        model.resource_id == appointment_id,
                    )
                ).scalars().all()
            elif model is DailyQueueCounter:
                rows = db.session.execute(
                    select(model).where(model.doctor_id == context['doctor'].doctor_id)
                ).scalars().all()
            elif model is Appointment:
                rows = db.session.execute(
                    select(model).where(model.appointment_id == appointment_id)
                ).scalars().all()
            elif model is Notification:
                rows = db.session.execute(
                    select(model).where(model.appointment_id == appointment_id)
                ).scalars().all()
            else:
                rows = db.session.execute(
                    select(model).where(model.appointment_id == appointment_id)
                ).scalars().all()
            for row in rows:
                db.session.delete(row)
        db.session.commit()
        slot = db.session.get(Slot, slot_id)
        if slot is not None:
            delete_slot(slot_id, db.session.get(User, context['doctor'].user_id))


def test_check_in_repeated_and_concurrent_returns_one_token(railway_check_in_context):
    context = railway_check_in_context
    try:
        app = context['app']
        slot_start = context['slot'].start_at

        def check_in():
            with app.app_context():
                actor = db.session.get(User, context['receptionist'].user_id)
                return check_in_appointment(
                    context['appointment'].appointment_id,
                    1,
                    actor,
                    now=slot_start,
                )

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _index: check_in(), range(2)))

        assert len(results) == 2
        assert results[0][1]['tokenNumber'] == results[1][1]['tokenNumber']
        assert results[0][1]['doctorId'] == context['doctor'].doctor_id
        assert sum(bool(result[2]) for result in results) == 1

        with app.app_context():
            appointment = db.session.get(Appointment, context['appointment'].appointment_id)
            assert appointment.status.value == 'CHECKED_IN'
            assert appointment.version == 2
            queues = db.session.execute(
                select(Queue).where(
                    Queue.appointment_id == context['appointment'].appointment_id
                )
            ).scalars().all()
            assert len(queues) == 1
            assert queues[0].token_number == results[0][1]['tokenNumber']
    finally:
        _cleanup_check_in(context)
