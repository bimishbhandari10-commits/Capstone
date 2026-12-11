from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from app import db
from app.models import Notification, NotificationStatus, NotificationType
from app.services.appointment_service import AppointmentError, reschedule_appointment
from app.services.notification_events import create_reschedule_notification_events
from app.validation import MAX_SIGNED_INT32, MAX_SIGNED_INT64


@pytest.fixture
def patient_actor():
    return SimpleNamespace(role=SimpleNamespace(role_name='patient'))


@pytest.mark.parametrize(
    ('appointment_id', 'new_slot_id', 'version'),
    [
        (0, 1, 1),
        (1, 0, 1),
        (1, 2, 0),
        (True, 1, 1),
        (1, True, 1),
        (1, 2, True),
        (MAX_SIGNED_INT64 + 1, 2, 1),
        (1, MAX_SIGNED_INT64 + 1, 1),
        (1, 2, MAX_SIGNED_INT32 + 1),
    ],
)
def test_reschedule_requires_positive_integer_ids_and_version(
    patient_actor,
    appointment_id,
    new_slot_id,
    version,
):
    with pytest.raises(AppointmentError) as error:
        reschedule_appointment(appointment_id, new_slot_id, version, patient_actor)

    assert error.value.code == 'VALIDATION_ERROR'


def test_anonymous_user_cannot_reschedule_an_appointment(client):
    response = client.post(
        '/api/v1/appointments/1/reschedule',
        json={'new_slot_id': 2, 'expected_version': 1},
    )

    assert response.status_code == 401


def test_reschedule_notification_events_are_versioned_and_use_the_new_slot(client):
    now = datetime(2035, 1, 1, 12, 0)
    appointment = SimpleNamespace(
        appointment_id=456,
        version=3,
        slot=SimpleNamespace(start_at=now + timedelta(days=2)),
    )

    with client.application.app_context():
        create_reschedule_notification_events(appointment, reminder_lead_hours=24, now=now)
        events = [
            item for item in db.session.new
            if isinstance(item, Notification)
        ]

        assert [(item.type, item.status) for item in events] == [
            (NotificationType.CONFIRMATION, NotificationStatus.DELIVERED),
            (NotificationType.REMINDER, NotificationStatus.PENDING),
        ]
        assert {item.event_key for item in events} == {
            'appointment:456:reschedule:v3:confirmation',
            'appointment:456:reschedule:v3:reminder',
        }
        assert events[1].due_at == now + timedelta(days=2) - timedelta(hours=24)
        db.session.rollback()
