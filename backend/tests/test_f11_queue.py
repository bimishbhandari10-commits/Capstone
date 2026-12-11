from types import SimpleNamespace

import pytest

from app.models import QueueState
from app.services.queue_service import (
    TRANSITION_RULES,
    QueueError,
    call_next,
    list_queue,
    transition_queue_entry,
)
from app.validation import MAX_SIGNED_INT32, MAX_SIGNED_INT64


def _actor(role_name='doctor'):
    return SimpleNamespace(role=SimpleNamespace(role_name=role_name), user_id=15)


def test_call_next_is_doctor_only():
    for role_name in ('patient', 'receptionist', 'administrator'):
        try:
            call_next(_actor(role_name))
        except QueueError as error:
            assert error.code == 'FORBIDDEN'
            assert error.status == 403
        else:
            raise AssertionError(f'{role_name} role must be denied.')


def test_list_queue_is_restricted_to_receptionist_and_doctor():
    for role_name in ('patient', 'administrator'):
        try:
            list_queue(_actor(role_name))
        except QueueError as error:
            assert error.code == 'FORBIDDEN'
            assert error.status == 403
        else:
            raise AssertionError(f'{role_name} role must be denied.')


def test_list_queue_rejects_invalid_state_before_database_access():
    try:
        list_queue(_actor('receptionist'), state='NOT_A_STATE')
    except QueueError as error:
        assert error.code == 'VALIDATION_ERROR'
        assert error.status == 422
    else:
        raise AssertionError('Invalid queue state must be rejected.')


def test_transition_is_restricted_to_doctor_and_receptionist():
    for role_name in ('patient', 'administrator'):
        try:
            transition_queue_entry(1, QueueState.CANCELLED, 1, _actor(role_name), 'reason')
        except QueueError as error:
            assert error.code == 'FORBIDDEN'
            assert error.status == 403
        else:
            raise AssertionError(f'{role_name} role must be denied.')


@pytest.mark.parametrize(
    'queue_id,expected_version',
    (
        (0, 1),
        (True, 1),
        (MAX_SIGNED_INT64 + 1, 1),
        (1, 0),
        (1, True),
        (1, MAX_SIGNED_INT32 + 1),
    ),
)
def test_transition_requires_positive_ids_and_version(queue_id, expected_version):
    try:
        transition_queue_entry(queue_id, QueueState.CANCELLED, expected_version, _actor(), 'reason')
    except QueueError as error:
        assert error.code == 'VALIDATION_ERROR'
        assert error.status == 422
    else:
        raise AssertionError('Invalid transition input must be rejected.')


def test_transition_rejects_unknown_target_state():
    try:
        transition_queue_entry(1, 'CALLED', 1, _actor(), None)
    except QueueError as error:
        assert error.code == 'VALIDATION_ERROR'
        assert error.status == 422
    else:
        raise AssertionError('A non-enum target state must be rejected.')


def test_transition_requires_reason_for_skip_and_cancel():
    for target_state in (QueueState.SKIPPED, QueueState.CANCELLED):
        try:
            transition_queue_entry(1, target_state, 1, _actor(), None)
        except QueueError as error:
            assert error.code == 'VALIDATION_ERROR'
            assert error.status == 422
        else:
            raise AssertionError(f'{target_state} must require a reason.')


def test_transition_rejects_malformed_reason():
    try:
        transition_queue_entry(1, QueueState.WAITING, 1, _actor(), 123)
    except QueueError as error:
        assert error.code == 'VALIDATION_ERROR'
        assert error.status == 422
    else:
        raise AssertionError('A non-string reason must be rejected.')


def test_transition_rules_match_the_state_model():
    doctor = frozenset({'doctor'})
    reception = frozenset({'receptionist'})

    assert TRANSITION_RULES[(QueueState.CALLED, QueueState.SERVING)] == doctor
    assert TRANSITION_RULES[(QueueState.CALLED, QueueState.SKIPPED)] == doctor
    assert TRANSITION_RULES[(QueueState.SKIPPED, QueueState.WAITING)] == doctor
    assert TRANSITION_RULES[(QueueState.SERVING, QueueState.COMPLETED)] == doctor
    assert TRANSITION_RULES[(QueueState.WAITING, QueueState.CANCELLED)] == reception
    assert TRANSITION_RULES[(QueueState.CALLED, QueueState.CANCELLED)] == reception
    assert TRANSITION_RULES[(QueueState.SKIPPED, QueueState.CANCELLED)] == reception


def test_terminal_states_never_reopen_and_waiting_cannot_be_called_by_transition():
    terminal_states = (QueueState.COMPLETED, QueueState.CANCELLED)
    for terminal in terminal_states:
        for target in QueueState:
            assert (terminal, target) not in TRANSITION_RULES
    assert (QueueState.WAITING, QueueState.CALLED) not in TRANSITION_RULES


def test_anonymous_user_cannot_read_or_change_the_queue(client):
    assert client.get('/api/v1/queue').status_code == 401
    assert client.post('/api/v1/queue/call-next', json={}).status_code == 401
    assert client.post(
        '/api/v1/queue/1/transition',
        json={'target_state': 'CANCELLED', 'expected_version': 1, 'reason': 'left'},
    ).status_code == 401
