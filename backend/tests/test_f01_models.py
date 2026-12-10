from app import db
from app.models import (
    Appointment,
    Reservation,
)


CANONICAL_TABLES = {
    'roles',
    'users',
    'patients',
    'doctors',
    'slots',
    'appointments',
    'reservations',
    'queue',
    'daily_queue_counters',
    'notifications',
    'audit_logs',
    'sessions',
}


def test_f01_metadata_contains_exactly_the_canonical_tables():
    assert set(db.metadata.tables) == CANONICAL_TABLES


def test_reservation_has_composite_foreign_key():
    reservation = db.metadata.tables['reservations']
    foreign_keys = list(reservation.foreign_keys)

    composite = next(
        (
            foreign_key
            for foreign_key in foreign_keys
            if foreign_key.target_fullname == 'appointments.slot_id'
        ),
        None,
    )
    assert composite is not None
    assert composite.constraint.name == 'fk_reservations_appointment_slot'
    assert {'appointment_id', 'slot_id'} == {
        column.name for column in composite.constraint.columns
    }


def test_appointment_slot_reservation_unique_pair_mapping():
    appointment = db.metadata.tables['appointments']
    reservation = db.metadata.tables['reservations']

    assert any(
        set(constraint.columns.keys()) == {'appointment_id', 'slot_id'}
        for constraint in appointment.constraints
        if hasattr(constraint, 'columns')
    )
    assert any(
        constraint.name == 'uq_appointments_id_slot'
        for constraint in appointment.constraints
    )
    assert reservation.c.slot_id.primary_key
    assert reservation.c.appointment_id.unique
