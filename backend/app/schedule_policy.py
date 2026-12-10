from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


WEEKDAY_NAMES = ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')


@dataclass(frozen=True)
class SchedulePolicy:
    timezone_name: str
    timezone: ZoneInfo
    opening_time: time
    closing_time: time
    operating_days: frozenset[int]
    slot_duration_minutes: int


class SlotValidationError(ValueError):
    pass


def load_schedule_policy(settings) -> SchedulePolicy:
    timezone_name = settings.get('CLINIC_TIMEZONE', 'Asia/Kathmandu')
    try:
        clinic_timezone = ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, TypeError):
        raise ValueError('CLINIC_TIMEZONE must be a supported IANA timezone.') from None

    try:
        opening_time = time.fromisoformat(settings.get('CLINIC_OPEN_TIME', '09:00'))
        closing_time = time.fromisoformat(settings.get('CLINIC_CLOSE_TIME', '17:00'))
    except (TypeError, ValueError):
        raise ValueError('Clinic opening and closing times must use HH:MM format.') from None
    if opening_time.tzinfo is not None or closing_time.tzinfo is not None:
        raise ValueError('Clinic opening and closing times must be local wall times.')

    operating_days = settings.get('CLINIC_OPERATING_DAYS', (0, 1, 2, 3, 4))
    if (
        not isinstance(operating_days, (tuple, list, set, frozenset))
        or not operating_days
        or any(type(day) is not int or day < 0 or day > 6 for day in operating_days)
    ):
        raise ValueError('CLINIC_OPERATING_DAYS must contain weekday numbers from 0 to 6.')

    slot_duration_minutes = settings.get('APPOINTMENT_SLOT_MINUTES', 30)
    if type(slot_duration_minutes) is not int or slot_duration_minutes < 1:
        raise ValueError('APPOINTMENT_SLOT_MINUTES must be a positive integer.')

    open_minutes = opening_time.hour * 60 + opening_time.minute
    close_minutes = closing_time.hour * 60 + closing_time.minute
    if (
        opening_time.second
        or opening_time.microsecond
        or closing_time.second
        or closing_time.microsecond
        or close_minutes <= open_minutes
        or (close_minutes - open_minutes) % slot_duration_minutes
    ):
        raise ValueError('Clinic hours must form a positive whole number of appointment slots.')

    return SchedulePolicy(
        timezone_name=timezone_name,
        timezone=clinic_timezone,
        opening_time=opening_time,
        closing_time=closing_time,
        operating_days=frozenset(operating_days),
        slot_duration_minutes=slot_duration_minutes,
    )


def _parse_qualified_timestamp(value, field_name: str, policy: SchedulePolicy):
    if not isinstance(value, str) or 'T' not in value:
        raise SlotValidationError(f'{field_name} must be an ISO timestamp with an explicit UTC offset.')
    try:
        parsed = datetime.fromisoformat(value[:-1] + '+00:00' if value.endswith('Z') else value)
    except ValueError:
        raise SlotValidationError(f'{field_name} must be a valid ISO timestamp.') from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise SlotValidationError(f'{field_name} must include an explicit UTC offset.')

    local_time = parsed.astimezone(policy.timezone)
    if parsed.utcoffset() != local_time.utcoffset():
        raise SlotValidationError(f'{field_name} offset does not match the clinic timezone.')
    return parsed, local_time


def validate_slot_window(start_value, end_value, policy: SchedulePolicy, now=None):
    start, local_start = _parse_qualified_timestamp(start_value, 'start_at', policy)
    end, local_end = _parse_qualified_timestamp(end_value, 'end_at', policy)

    if start.second or start.microsecond or end.second or end.microsecond:
        raise SlotValidationError('Slot times must be set on whole minutes.')
    if local_start.date() != local_end.date():
        raise SlotValidationError('A slot must start and end on the same clinic-local date.')
    if local_start.weekday() not in policy.operating_days:
        raise SlotValidationError('The selected date is outside clinic operating days.')
    duration = timedelta(minutes=policy.slot_duration_minutes)
    local_duration = local_end.replace(tzinfo=None) - local_start.replace(tzinfo=None)
    if end - start != duration or local_duration != duration:
        raise SlotValidationError(
            f'Slots must be exactly {policy.slot_duration_minutes} minutes long.'
        )

    opening_minutes = policy.opening_time.hour * 60 + policy.opening_time.minute
    closing_minutes = policy.closing_time.hour * 60 + policy.closing_time.minute
    start_minutes = local_start.hour * 60 + local_start.minute
    end_minutes = local_end.hour * 60 + local_end.minute
    if (
        start_minutes < opening_minutes
        or end_minutes > closing_minutes
        or (start_minutes - opening_minutes) % policy.slot_duration_minutes
    ):
        raise SlotValidationError(
            'Slot must align with the configured duration and fit within clinic hours.'
        )

    current_time = now or datetime.now(timezone.utc)
    if current_time.tzinfo is None:
        current_time = current_time.replace(tzinfo=timezone.utc)
    if start <= current_time:
        raise SlotValidationError('Slots must start in the future.')

    return (
        start.astimezone(timezone.utc).replace(tzinfo=None),
        end.astimezone(timezone.utc).replace(tzinfo=None),
    )
