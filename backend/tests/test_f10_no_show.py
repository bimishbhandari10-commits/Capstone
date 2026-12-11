from types import SimpleNamespace

from app.services.arrival_service import ArrivalError, mark_no_show
from app.validation import MAX_SIGNED_INT32, MAX_SIGNED_INT64


def _actor(role_name='receptionist'):
    return SimpleNamespace(role=SimpleNamespace(role_name=role_name), user_id=15)


def test_no_show_is_receptionist_only():
    for role_name in ('patient', 'doctor', 'administrator'):
        try:
            mark_no_show(1, 1, _actor(role_name))
        except ArrivalError as error:
            assert error.code == 'FORBIDDEN'
            assert error.status == 403
        else:
            raise AssertionError(f'{role_name} role must be denied.')


def test_no_show_requires_positive_ids_and_version():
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
            mark_no_show(appointment_id, expected_version, _actor())
        except ArrivalError as error:
            assert error.code == 'VALIDATION_ERROR'
            assert error.status == 422
        else:
            raise AssertionError('Invalid no-show input must be rejected.')


def test_anonymous_user_cannot_record_no_show(client):
    response = client.post(
        '/api/v1/appointments/1/no-show',
        json={'expected_version': 1},
    )

    assert response.status_code == 401


def test_no_show_route_requires_authentication_before_payload_validation(client):
    response = client.post(
        '/api/v1/appointments/1/no-show',
        json={'expected_version': 'not-a-number'},
    )

    assert response.status_code == 401
