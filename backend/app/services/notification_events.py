from datetime import datetime, timedelta, timezone

from app import db
from app.models import (
    Appointment,
    Notification,
    NotificationStatus,
    NotificationType,
)


def _utc_naive(value: datetime) -> datetime:
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def _validate_reminder_lead_hours(reminder_lead_hours: int) -> None:
    if isinstance(reminder_lead_hours, bool) or not isinstance(reminder_lead_hours, int) or reminder_lead_hours < 1:
        raise ValueError('REMINDER_LEAD_HOURS must be a positive integer.')


def _add_confirmation(
    appointment: Appointment,
    event_key: str,
    now: datetime,
) -> None:
    db.session.add(Notification(
        appointment_id=appointment.appointment_id,
        event_key=event_key,
        type=NotificationType.CONFIRMATION,
        due_at=now,
        status=NotificationStatus.DELIVERED,
        delivered_at=now,
    ))


def _add_reminder(
    appointment: Appointment,
    reminder_lead_hours: int,
    event_key: str,
    now: datetime,
) -> None:
    slot_start = _utc_naive(appointment.slot.start_at)
    reminder_due_at = slot_start - timedelta(hours=reminder_lead_hours)
    if reminder_due_at > now:
        db.session.add(Notification(
            appointment_id=appointment.appointment_id,
            event_key=event_key,
            type=NotificationType.REMINDER,
            due_at=reminder_due_at,
            status=NotificationStatus.PENDING,
        ))


def create_booking_notification_events(
    appointment: Appointment,
    reminder_lead_hours: int,
    now: datetime | None = None,
) -> None:
    _validate_reminder_lead_hours(reminder_lead_hours)
    now = _utc_naive(now or datetime.now(timezone.utc))
    _add_confirmation(
        appointment,
        f'appointment:{appointment.appointment_id}:confirmation:v1',
        now,
    )
    _add_reminder(
        appointment,
        reminder_lead_hours,
        f'appointment:{appointment.appointment_id}:reminder:v1',
        now,
    )


def create_reschedule_notification_events(
    appointment: Appointment,
    reminder_lead_hours: int,
    now: datetime | None = None,
) -> None:
    _validate_reminder_lead_hours(reminder_lead_hours)
    now = _utc_naive(now or datetime.now(timezone.utc))
    event_prefix = f'appointment:{appointment.appointment_id}:reschedule:v{appointment.version}'
    _add_confirmation(appointment, f'{event_prefix}:confirmation', now)
    _add_reminder(
        appointment,
        reminder_lead_hours,
        f'{event_prefix}:reminder',
        now,
    )
