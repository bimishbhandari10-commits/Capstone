import pytest

from app.services.appointment_service import (
    AppointmentError,
    book_appointment,
    validate_idempotency_key,
)
from app.services.notification_events import create_booking_notification_events
from app.validation import MAX_SIGNED_INT64
from app import db
from app.models import Notification, NotificationStatus, NotificationType


def test_idempotency_key_requires_a_bounded_safe_value():
    assert validate_idempotency_key('f05-request-123') == 'f05-request-123'
    for invalid_key in ('', 'contains spaces', 'x' * 129, None):
        with pytest.raises(AppointmentError) as error:
            validate_idempotency_key(invalid_key)
        assert error.value.code == 'VALIDATION_ERROR'


def test_booking_rejects_out_of_range_slot_ids_before_database_access():
    from types import SimpleNamespace

    actor = SimpleNamespace(role=SimpleNamespace(role_name='patient'))
    with pytest.raises(AppointmentError) as error:
        book_appointment(MAX_SIGNED_INT64 + 1, None, actor, 'f05-request-123')
    assert error.value.code == 'VALIDATION_ERROR'


def test_booking_notifications_deliver_confirmation_and_schedule_eligible_reminder(client):
    from datetime import datetime, timedelta
    from types import SimpleNamespace

    now = datetime(2034, 12, 1, 12, 0)
    appointment = SimpleNamespace(
        appointment_id=123,
        slot=SimpleNamespace(start_at=now + timedelta(days=2)),
    )
    with client.application.app_context():
        create_booking_notification_events(appointment, reminder_lead_hours=24, now=now)
        events = [
            item for item in db.session.new
            if isinstance(item, Notification)
        ]
        assert [(item.type, item.status) for item in events] == [
            (NotificationType.CONFIRMATION, NotificationStatus.DELIVERED),
            (NotificationType.REMINDER, NotificationStatus.PENDING),
        ]
        assert events[0].delivered_at == now
        assert events[1].due_at == now + timedelta(days=1)
        db.session.rollback()


def test_booking_within_reminder_lead_time_emits_only_confirmation(client):
    from datetime import datetime, timedelta
    from types import SimpleNamespace

    now = datetime(2034, 12, 1, 12, 0)
    appointment = SimpleNamespace(
        appointment_id=124,
        slot=SimpleNamespace(start_at=now + timedelta(hours=12)),
    )
    with client.application.app_context():
        create_booking_notification_events(appointment, reminder_lead_hours=24, now=now)
        events = [
            item for item in db.session.new
            if isinstance(item, Notification)
        ]
        assert len(events) == 1
        assert events[0].type == NotificationType.CONFIRMATION
        db.session.rollback()


def test_appointment_routes_reject_anonymous_requests(client):
    assert client.get('/api/v1/appointments').status_code == 401
    assert client.get('/api/v1/appointments/1').status_code == 401
    assert client.post('/api/v1/appointments', json={}).status_code == 401
