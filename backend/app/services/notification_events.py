from datetime import datetime, timedelta, timezone

from app import db
from app.models import (
    Appointment,
    Notification,
    NotificationStatus,
    NotificationType,
)


def create_booking_notification_events(
    appointment: Appointment,
    reminder_lead_hours: int,
    now: datetime | None = None,
) -> None:
    if isinstance(reminder_lead_hours, bool) or not isinstance(reminder_lead_hours, int) or reminder_lead_hours < 1:
        raise ValueError('REMINDER_LEAD_HOURS must be a positive integer.')
    now = now or datetime.now(timezone.utc).replace(tzinfo=None)
    slot_start = appointment.slot.start_at
    if slot_start.tzinfo is not None:
        slot_start = slot_start.astimezone(timezone.utc).replace(tzinfo=None)

    db.session.add(Notification(
        appointment_id=appointment.appointment_id,
        event_key=f'appointment:{appointment.appointment_id}:confirmation:v1',
        type=NotificationType.CONFIRMATION,
        due_at=now,
        status=NotificationStatus.DELIVERED,
        delivered_at=now,
    ))

    reminder_due_at = slot_start - timedelta(hours=reminder_lead_hours)
    if reminder_due_at > now:
        db.session.add(Notification(
            appointment_id=appointment.appointment_id,
            event_key=f'appointment:{appointment.appointment_id}:reminder:v1',
            type=NotificationType.REMINDER,
            due_at=reminder_due_at,
            status=NotificationStatus.PENDING,
        ))
