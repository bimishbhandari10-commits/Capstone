from types import SimpleNamespace

import pytest

from app.services.appointment_service import AppointmentError, cancel_appointment


@pytest.fixture
def patient_actor():
    return SimpleNamespace(role=SimpleNamespace(role_name='patient'))


@pytest.mark.parametrize('version', [None, 0, True, '1'])
def test_cancellation_requires_a_positive_integer_version(patient_actor, version):
    with pytest.raises(AppointmentError) as error:
        cancel_appointment(1, version, patient_actor)

    assert error.value.code == 'VALIDATION_ERROR'


@pytest.mark.parametrize('reason', [123, 'x' * 501, 'has\ncontrol'])
def test_cancellation_rejects_unsafe_reason(patient_actor, reason):
    with pytest.raises(AppointmentError) as error:
        cancel_appointment(1, 1, patient_actor, reason)

    assert error.value.code == 'VALIDATION_ERROR'


def test_anonymous_user_cannot_cancel_an_appointment(client):
    response = client.post(
        '/api/v1/appointments/1/cancel',
        json={'expected_version': 1},
    )

    assert response.status_code == 401
