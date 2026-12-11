from datetime import date, datetime
from types import SimpleNamespace

import pytest

from app.models import QueueState
from app.services.queue_service import (
    QueueError,
    get_appointment_queue,
    patient_queue_payload,
)
from app.validation import MAX_SIGNED_INT64


def _actor(role_name='patient'):
    return SimpleNamespace(role=SimpleNamespace(role_name=role_name), user_id=15)


def test_administrator_cannot_read_an_appointment_queue():
    try:
        get_appointment_queue(1, _actor('administrator'))
    except QueueError as error:
        assert error.code == 'FORBIDDEN'
        assert error.status == 403
    else:
        raise AssertionError('Administrators must not read identifiable queue data.')


@pytest.mark.parametrize('appointment_id', (0, -1, True, MAX_SIGNED_INT64 + 1))
def test_queue_read_requires_a_positive_appointment_id(appointment_id):
    for role_name in ('patient', 'receptionist', 'doctor'):
        try:
            get_appointment_queue(appointment_id, _actor(role_name))
        except QueueError as error:
            assert error.code == 'VALIDATION_ERROR'
            assert error.status == 422
        else:
            raise AssertionError('Invalid appointment_id must be rejected.')


def test_patient_payload_exposes_only_own_token_and_state():
    entry = SimpleNamespace(
        appointment_id=7,
        token_number=4,
        state=QueueState.WAITING,
        clinic_date=date(2026, 12, 11),
        check_in_at=datetime(2026, 12, 11, 9, 15),
    )
    payload = patient_queue_payload(entry)

    assert payload == {
        'appointmentId': 7,
        'tokenNumber': 4,
        'state': 'WAITING',
        'clinicDate': '2026-12-11',
        'checkInAt': '2026-12-11T09:15:00Z',
    }
    assert 'patient' not in payload
    assert 'doctor' not in payload
    assert 'version' not in payload


def test_anonymous_user_cannot_read_an_appointment_queue(client):
    assert client.get('/api/v1/appointments/1/queue').status_code == 401
