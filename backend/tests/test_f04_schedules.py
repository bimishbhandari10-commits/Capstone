from datetime import datetime, timezone

import pytest

from app.schedule_policy import (
    SlotValidationError,
    load_schedule_policy,
    validate_slot_window,
)


@pytest.fixture
def schedule_policy():
    return load_schedule_policy({
        'CLINIC_TIMEZONE': 'Asia/Kathmandu',
        'CLINIC_OPEN_TIME': '09:00',
        'CLINIC_CLOSE_TIME': '17:00',
        'CLINIC_OPERATING_DAYS': (0, 1, 2, 3, 4),
        'APPOINTMENT_SLOT_MINUTES': 30,
    })


def test_valid_slot_is_converted_from_clinic_offset_to_utc(schedule_policy):
    start, end = validate_slot_window(
        '2030-01-07T09:00:00+05:45',
        '2030-01-07T09:30:00+05:45',
        schedule_policy,
        now=datetime(2029, 1, 1, tzinfo=timezone.utc),
    )

    assert start == datetime(2030, 1, 7, 3, 15)
    assert end == datetime(2030, 1, 7, 3, 45)


@pytest.mark.parametrize(
    ('start_at', 'end_at', 'now', 'message'),
    [
        (
            '2030-01-07T09:00:00',
            '2030-01-07T09:30:00',
            datetime(2029, 1, 1, tzinfo=timezone.utc),
            'explicit UTC offset',
        ),
        (
            '2030-01-07T09:00:00+00:00',
            '2030-01-07T09:30:00+00:00',
            datetime(2029, 1, 1, tzinfo=timezone.utc),
            'does not match the clinic timezone',
        ),
        (
            '2030-01-07T09:00:00+05:45',
            '2030-01-07T09:15:00+05:45',
            datetime(2029, 1, 1, tzinfo=timezone.utc),
            'exactly 30 minutes',
        ),
        (
            '2030-01-07T08:30:00+05:45',
            '2030-01-07T09:00:00+05:45',
            datetime(2029, 1, 1, tzinfo=timezone.utc),
            'fit within clinic hours',
        ),
        (
            '2030-01-12T09:00:00+05:45',
            '2030-01-12T09:30:00+05:45',
            datetime(2029, 1, 1, tzinfo=timezone.utc),
            'outside clinic operating days',
        ),
        (
            '2030-01-07T09:00:00+05:45',
            '2030-01-07T09:30:00+05:45',
            datetime(2030, 1, 7, 3, 15, tzinfo=timezone.utc),
            'start in the future',
        ),
        (
            '2030-01-07T09:00:00+05:45',
            '2030-01-07T09:30:00+05:45',
            datetime(2030, 1, 7, 3, 16, tzinfo=timezone.utc),
            'start in the future',
        ),
    ],
)
def test_slot_policy_rejects_invalid_time_windows(
    schedule_policy,
    start_at,
    end_at,
    now,
    message,
):
    with pytest.raises(SlotValidationError, match=message):
        validate_slot_window(start_at, end_at, schedule_policy, now=now)


def test_schedule_config_rejects_non_divisible_clinic_hours():
    with pytest.raises(ValueError, match='whole number of appointment slots'):
        load_schedule_policy({
            'CLINIC_TIMEZONE': 'Asia/Kathmandu',
            'CLINIC_OPEN_TIME': '09:00',
            'CLINIC_CLOSE_TIME': '17:10',
            'CLINIC_OPERATING_DAYS': (0, 1, 2, 3, 4),
            'APPOINTMENT_SLOT_MINUTES': 30,
        })


def test_schedule_config_endpoint_returns_confirmed_demo_policy(client):
    response = client.get('/api/v1/auth/config')

    assert response.status_code == 200
    assert response.get_json()['data'] == {
        'clinicName': 'SmartCare Clinic',
        'timezone': 'Asia/Kathmandu',
        'openTime': '09:00',
        'closeTime': '17:00',
        'operatingDays': [0, 1, 2, 3, 4],
        'operatingDayNames': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'],
        'slotDurationMinutes': 30,
    }


def test_slot_endpoints_reject_anonymous_requests(client):
    assert client.get('/api/v1/slots').status_code == 401
    assert client.post('/api/v1/slots', json={}).status_code == 401
    assert client.patch('/api/v1/slots/1', json={}).status_code == 401
    assert client.delete('/api/v1/slots/1').status_code == 401
