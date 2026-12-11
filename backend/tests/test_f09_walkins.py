from datetime import date
from types import SimpleNamespace

from app.services.arrival_service import ArrivalError, create_walk_in
from app.validation import MAX_SIGNED_INT64


def _actor(role_name='receptionist'):
    return SimpleNamespace(
        role=SimpleNamespace(role_name=role_name),
        user_id=20,
    )


def test_anonymous_user_cannot_create_walk_in(client):
    response = client.post(
        '/api/v1/walk-ins',
        json={'patient_id': 1, 'slot_id': 1},
    )

    assert response.status_code == 401


def test_patient_role_cannot_create_walk_in():
    try:
        create_walk_in(
            1,
            1,
            _actor('patient'),
            'walkin-key',
        )
    except ArrivalError as error:
        assert error.code == 'FORBIDDEN'
        assert error.status == 403
    else:
        raise AssertionError('Patient role must be denied.')


def test_walk_in_requires_positive_ids():
    cases = (
        (0, 1),
        (True, 1),
        (MAX_SIGNED_INT64 + 1, 1),
        (1, 0),
        (1, True),
    )
    for slot_id, patient_id in cases:
        try:
            create_walk_in(
                slot_id,
                patient_id,
                _actor(),
                'walkin-key',
            )
        except ArrivalError as error:
            assert error.code == 'VALIDATION_ERROR'
            assert error.status == 422
        else:
            raise AssertionError('Invalid walk-in input must be rejected.')


def test_walk_in_route_requires_authentication_before_payload_validation(client):
    response = client.post(
        '/api/v1/walk-ins',
        json={'patient_id': 1},
    )

    assert response.status_code == 401


def test_walk_in_route_requires_authentication_for_invalid_date(client):
    response = client.post(
        '/api/v1/walk-ins',
        json={'patient_id': 1, 'slot_id': 1, 'date': 'not-a-date'},
    )

    assert response.status_code == 401


def test_walk_in_rejects_a_different_clinic_date(client):
    with client.application.app_context():
        try:
            create_walk_in(
                1,
                1,
                _actor(),
                'walkin-date-key',
                requested_date=date(1999, 1, 4),
            )
        except ArrivalError as error:
            assert error.code == 'WALK_IN_DATE_CONFLICT'
            assert error.status == 409
        else:
            raise AssertionError('A walk-in for another clinic date must be denied.')
