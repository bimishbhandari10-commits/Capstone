from sqlalchemy import or_

from app.models import Patient, User


def search_patients(search: str | None, page: int, limit: int):
    query = Patient.query.join(Patient.user)

    if search:
        term = f'%{search.strip()}%'
        query = query.filter(or_(
            User.name.ilike(term),
            User.email.ilike(term),
            Patient.contact_number.ilike(term),
        ))

    total = query.order_by(None).count()
    patients = (
        query.order_by(User.name.asc(), Patient.patient_id.asc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return [
        {
            'patientId': patient.patient_id,
            'name': patient.user.name,
            'email': patient.user.email,
            'active': patient.user.active,
            'contactNumber': patient.contact_number,
        }
        for patient in patients
    ], total
