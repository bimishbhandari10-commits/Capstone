import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta, timezone

import pytest
from sqlalchemy import select, text
from sqlalchemy.engine import make_url

from app import create_app, db
from app.models import Appointment, AppointmentStatus, Doctor, Patient, Reservation, Slot, User
from app.schedule_policy import load_schedule_policy
from app.services.schedule_service import (
    ScheduleError,
    create_slot,
    delete_slot,
    list_slots,
    update_slot,
)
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
def railway_schedule_context():
    app_url = make_url(Config.SQLALCHEMY_DATABASE_URI)
    if not _is_railway_host(app_url.host):
        pytest.fail('Railway integration test guard rejected the configured application host.')

    app = create_app(Config)
    with app.app_context():
        connected_schema = db.session.execute(text('SELECT DATABASE()')).scalar_one()
        if connected_schema != app_url.database:
            pytest.fail('Railway integration test guard rejected the connected application schema.')

        policy = load_schedule_policy(app.config)
        doctors = db.session.execute(
            select(Doctor).join(Doctor.user).where(User.active.is_(True)).order_by(Doctor.doctor_id)
        ).scalars().all()
        if not doctors:
            pytest.skip('No active doctor is available for schedule integration checks.')

        doctor = doctors[0]
        windows = _find_future_windows(doctor.doctor_id, policy)
        if len(windows) < 3:
            pytest.skip('No three unoccupied synthetic schedule windows were found.')
        context = {
            'app': app,
            'doctor_id': doctor.doctor_id,
            'doctor_user_id': doctor.user_id,
            'doctors': [(item.doctor_id, item.user_id) for item in doctors],
            'windows': windows,
        }
        db.session.rollback()

    return context


def test_railway_schedule_crud_and_concurrent_overlap(railway_schedule_context):
    app = railway_schedule_context['app']
    user_id = railway_schedule_context['doctor_user_id']
    windows = railway_schedule_context['windows']
    created_slot_ids = []

    def create_concurrently():
        with app.app_context():
            actor = db.session.get(User, user_id)
            try:
                slot = create_slot(None, windows[2][0], windows[2][1], actor)
                return 'created', slot.slot_id
            except ScheduleError as error:
                return error.code, None

    try:
        with app.app_context():
            actor = db.session.get(User, user_id)
            slot = create_slot(None, windows[0][0], windows[0][1], actor)
            primary_slot_id = slot.slot_id
            created_slot_ids.append(primary_slot_id)

            updated = update_slot(primary_slot_id, windows[1][0], windows[1][1], actor)
            expected_start = (
                datetime.fromisoformat(windows[1][0])
                .astimezone(timezone.utc)
                .replace(tzinfo=None)
            )
            assert updated.start_at == expected_start

            with pytest.raises(ScheduleError) as overlap:
                create_slot(None, windows[1][0], windows[1][1], actor)
            assert overlap.value.code == 'SLOT_UNAVAILABLE'

        with ThreadPoolExecutor(max_workers=2) as executor:
            outcomes = list(executor.map(lambda _: create_concurrently(), range(2)))
        created_slot_ids.extend(slot_id for status, slot_id in outcomes if status == 'created')
        assert [status for status, _ in outcomes].count('created') == 1
        assert [status for status, _ in outcomes].count('SLOT_UNAVAILABLE') == 1

        with app.app_context():
            actor = db.session.get(User, user_id)
            delete_slot(primary_slot_id, actor)
            created_slot_ids.remove(primary_slot_id)
            assert db.session.get(Slot, primary_slot_id) is None
    finally:
        for slot_id in created_slot_ids:
            with app.app_context():
                actor = db.session.get(User, user_id)
                if db.session.get(Slot, slot_id) is not None:
                    delete_slot(slot_id, actor)


def test_railway_referenced_slots_are_protected(railway_schedule_context):
    doctor_id = railway_schedule_context['doctor_id']
    user_id = railway_schedule_context['doctor_user_id']
    app = railway_schedule_context['app']
    slot_id = None
    appointment_id = None
    patient_id = None
    try:
        with app.app_context():
            actor = db.session.get(User, user_id)
            patient = db.session.execute(
                select(Patient)
                .join(Patient.user)
                .where(User.active.is_(True))
                .order_by(Patient.patient_id)
                .limit(1)
            ).scalar_one_or_none()
            if patient is None:
                pytest.skip('No synthetic patient is available for a temporary reference row.')
            patient_id = patient.patient_id
            patient_actor = db.session.get(User, patient.user_id)

            slot = create_slot(
                None,
                railway_schedule_context['windows'][0][0],
                railway_schedule_context['windows'][0][1],
                actor,
            )
            slot_id = slot.slot_id
            slot_date = datetime.fromisoformat(
                railway_schedule_context['windows'][0][0]
            ).date()
            patient_slots = list_slots(doctor_id, slot_date, slot_date, patient_actor)
            assert next(item for item in patient_slots if item['slotId'] == slot_id)['available']

            appointment = Appointment(
                patient_id=patient_id,
                slot_id=slot_id,
                status=AppointmentStatus.BOOKED,
            )
            db.session.add(appointment)
            db.session.commit()
            appointment_id = appointment.appointment_id
            db.session.add(Reservation(slot_id=slot_id, appointment_id=appointment_id))
            db.session.commit()

            patient_slots = list_slots(doctor_id, slot_date, slot_date, patient_actor)
            assert all(item['slotId'] != slot_id for item in patient_slots)
            doctor_slots = list_slots(None, slot_date, slot_date, actor)
            doctor_slot = next(item for item in doctor_slots if item['slotId'] == slot_id)
            assert doctor_slot['available'] is False

            with pytest.raises(ScheduleError) as update_error:
                update_slot(
                    slot_id,
                    railway_schedule_context['windows'][1][0],
                    railway_schedule_context['windows'][1][1],
                    actor,
                )
            assert update_error.value.code == 'SLOT_REFERENCED'

            with pytest.raises(ScheduleError) as delete_error:
                delete_slot(slot_id, actor)
            assert delete_error.value.code == 'SLOT_REFERENCED'
    finally:
        if slot_id is not None:
            with app.app_context():
                db.session.rollback()
                if appointment_id is not None:
                    reservation = db.session.execute(
                        select(Reservation).where(
                            Reservation.slot_id == slot_id,
                            Reservation.appointment_id == appointment_id,
                        )
                    ).scalar_one_or_none()
                    if reservation is not None:
                        db.session.delete(reservation)
                    test_appointment = db.session.execute(
                        select(Appointment).where(
                            Appointment.appointment_id == appointment_id,
                            Appointment.slot_id == slot_id,
                            Appointment.patient_id == patient_id,
                            Appointment.status == AppointmentStatus.BOOKED,
                        )
                    ).scalar_one_or_none()
                    if test_appointment is not None:
                        db.session.delete(test_appointment)
                    db.session.commit()
                actor = db.session.get(User, user_id)
                if db.session.get(Slot, slot_id) is not None:
                    delete_slot(slot_id, actor)


def test_railway_doctor_cannot_change_another_doctors_slot(railway_schedule_context):
    app = railway_schedule_context['app']
    primary_doctor_id = railway_schedule_context['doctor_id']
    primary_user_id = railway_schedule_context['doctor_user_id']
    other_doctors = [
        item for item in railway_schedule_context['doctors']
        if item[0] != primary_doctor_id
    ]
    if not other_doctors:
        pytest.skip('No second active doctor is available for the ownership check.')

    other_doctor_id, other_user_id = other_doctors[0]
    with app.app_context():
        policy = load_schedule_policy(app.config)
        other_windows = _find_future_windows(other_doctor_id, policy)
        if not other_windows:
            pytest.skip('No unoccupied future slot window is available for the second doctor.')

    slot_id = None
    try:
        with app.app_context():
            other_actor = db.session.get(User, other_user_id)
            other_slot = create_slot(
                None,
                other_windows[0][0],
                other_windows[0][1],
                other_actor,
            )
            slot_id = other_slot.slot_id

            primary_actor = db.session.get(User, primary_user_id)
            with pytest.raises(ScheduleError) as update_error:
                update_slot(
                    slot_id,
                    other_windows[0][0],
                    other_windows[0][1],
                    primary_actor,
                )
            assert update_error.value.status == 403

            with pytest.raises(ScheduleError) as delete_error:
                delete_slot(slot_id, primary_actor)
            assert delete_error.value.status == 403
    finally:
        if slot_id is not None:
            with app.app_context():
                other_actor = db.session.get(User, other_user_id)
                if db.session.get(Slot, slot_id) is not None:
                    delete_slot(slot_id, other_actor)
