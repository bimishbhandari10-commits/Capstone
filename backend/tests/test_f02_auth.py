import pytest

from app.security import (
    normalize_email,
    validate_password,
    validate_registration,
)


def test_normalized_email_is_consistent():
    assert normalize_email('  Patient@Example.COM  ') == 'patient@example.com'


def test_password_validation_enforces_length():
    assert validate_password('short') == 'Password must contain at least 12 characters.'
    assert validate_password('A-long-test-password') is None


def test_registration_validation_flags_invalid_fields():
    errors = validate_registration('', 'invalid', 'short', 'x' * 31)
    assert set(errors) == {'name', 'email', 'password', 'contact_number'}


def test_csrf_endpoint_sets_readable_token_cookie(client):
    response = client.get('/api/v1/auth/csrf')
    assert response.status_code == 200
    token = response.get_json()['data']['csrfToken']
    assert len(token) >= 20
    assert response.headers['Set-Cookie'].find('smartcare_csrf') >= 0


def test_me_returns_null_for_anonymous_session(client):
    response = client.get('/api/v1/auth/me')
    assert response.status_code == 200
    assert response.get_json() == {'data': {'user': None}}


def test_login_requires_csrf_for_mutation(client):
    response = client.post('/api/v1/auth/login', json={
        'email': 'patient@example.invalid',
        'password': 'A-long-test-password',
    })
    assert response.status_code == 403


def test_login_validation_reaches_safe_error_without_database(client):
    csrf = client.get('/api/v1/auth/csrf')
    token = csrf.get_json()['data']['csrfToken']
    response = client.post(
        '/api/v1/auth/login',
        json={'email': '', 'password': ''},
        headers={
            'X-CSRF-Token': token,
        },
    )
    assert response.status_code == 422


@pytest.mark.parametrize('payload', [[], 'not an object', 1])
def test_auth_mutations_reject_non_object_json(client, payload):
    csrf = client.get('/api/v1/auth/csrf').get_json()['data']['csrfToken']
    headers = {'X-CSRF-Token': csrf}

    login = client.post('/api/v1/auth/login', json=payload, headers=headers)
    registration = client.post('/api/v1/auth/register', json=payload, headers=headers)

    assert login.status_code == 422
    assert registration.status_code == 422
    assert login.get_json()['error']['code'] == 'VALIDATION_ERROR'
    assert registration.get_json()['error']['code'] == 'VALIDATION_ERROR'
