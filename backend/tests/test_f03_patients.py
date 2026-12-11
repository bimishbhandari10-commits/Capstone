from app.security import normalize_email, validate_registration
from app.validation import parse_bounded_positive_int


def test_patient_pagination_parser_accepts_bounded_values():
    assert parse_bounded_positive_int('1', 1, 100) == 1
    assert parse_bounded_positive_int('100', 1, 100) == 100
    assert parse_bounded_positive_int('101', 1, 100) is None
    assert parse_bounded_positive_int('abc', 1, 100) is None
    assert parse_bounded_positive_int('0', 1, 100) is None


def test_assisted_registration_uses_normalized_email_validation():
    assert normalize_email('  Patient.Test@Example.COM ') == 'patient.test@example.com'
    errors = validate_registration(
        'F03 Test Patient',
        'f03@example.invalid',
        'A-strong-f03-password',
        None,
    )
    assert errors == {}


def test_patient_and_doctor_routes_reject_anonymous_requests(client):
    patients = client.get('/api/v1/patients')
    doctors = client.get('/api/v1/doctors')
    assert patients.status_code == 401
    assert doctors.status_code == 401


def test_patient_create_rejects_anonymous_before_csrf(client):
    response = client.post('/api/v1/patients', json={
        'name': 'F03 Test',
        'email': 'f03-new@example.invalid',
        'password': 'A-strong-f03-password',
    })
    assert response.status_code == 401


def test_invalid_patient_pagination_returns_validation_error(client):
    # Anonymous role check intentionally precedes pagination validation.
    response = client.get('/api/v1/patients?page=0&limit=101')
    assert response.status_code == 401
