from app.models import Doctor, User


def list_doctors(include_inactive: bool = False):
    query = Doctor.query.join(Doctor.user)
    if not include_inactive:
        query = query.filter(User.active.is_(True))
    return [
        {
            'doctorId': doctor.doctor_id,
            'name': doctor.user.name,
            'email': doctor.user.email,
            'specialisation': doctor.specialisation,
            'active': doctor.user.active,
        }
        for doctor in query.order_by(Doctor.doctor_id.asc()).all()
    ]
