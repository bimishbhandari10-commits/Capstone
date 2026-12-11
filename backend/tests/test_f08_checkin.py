from datetime import date, datetime, timezone
from types import SimpleNamespace

from app.models import QueueState
from app.services.arrival_service import ArrivalError, check_in_appointment, queue_payload
from app.validation import MAX_SIGNED_INT32, MAX_SIGNED_INT64


def _actor(role_name):
    return SimpleNamespace(role=SimpleNamespace(role_name=role_name), user_id=12)


def test_check_in_requires_receptionist_role():
    try:
        check_in_appointment(1, 1, _actor('patient'))
    except ArrivalError as error:
        assert error.code == 'FORBIDDEN'
        assert error.status == 403
    else:
        raise AssertionError('Patient role must be denied.')


def test_check_in_requires_positive_ids_and_version():
    cases = (
        (0, 1),
        (True, 1),
        (MAX_SIGNED_INT64 + 1, 1),
        (1, 0),
        (1, True),
        (1, MAX_SIGNED_INT32 + 1),
    )
    for appointment_id, expected_version in cases:
        try:
            check_in_appointment(
                appointment_id,
                expected_version,
                _actor('receptionist'),
            )
        except ArrivalError as error:
            assert error.code == 'VALIDATION_ERROR'
            assert error.status == 422
        else:
            raise AssertionError('Invalid check-in input must be rejected.')


def test_queue_payload_contains_safe_role_fields():
    queue_entry = SimpleNamespace(
        queue_id=31,
        appointment_id=42,
        doctor_id=7,
        clinic_date=date(2035, 2, 3),
        token_number=4,
        state=QueueState.WAITING,
        check_in_at=datetime(2035, 2, 3, 3, 15, tzinfo=timezone.utc),
    )

    assert queue_payload(queue_entry) == {
        'queueId': 31,
        'appointmentId': 42,
        'doctorId': 7,
        'clinicDate': '2035-02-03',
        'tokenNumber': 4,
        'state': 'WAITING',
        'checkInAt': '2035-02-03T03:15:00Z',
    }


def test_anonymous_user_cannot_check_in(client):
    response = client.post(
        '/api/v1/appointments/1/check-in',
        json={'expected_version': 1},
    )

    assert response.status_code == 401
