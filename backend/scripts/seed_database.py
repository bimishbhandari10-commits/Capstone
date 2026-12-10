import getpass
import os
import sys
from datetime import datetime, timedelta, timezone

from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from werkzeug.security import generate_password_hash

from app import create_app, db
from app.models import Appointment, Doctor, Patient, Role, Slot, User


ACCOUNT_PASSWORD_ENV = 'DEMO_PASSWORD'


def main() -> None:
    password = os.getenv(ACCOUNT_PASSWORD_ENV, '').strip()
    if not password:
        try:
            password = getpass.getpass('Enter a synthetic demo password: ').strip()
        except (EOFError, KeyboardInterrupt):
            print('Seed cancelled: no demo password provided.', file=sys.stderr)
            raise SystemExit(2) from None
    if len(password) < 12:
        print('Seed cancelled: demo password must contain at least 12 characters.', file=sys.stderr)
        raise SystemExit(2)

    app = create_app()
    try:
        with app.app_context():
            with db.engine.begin() as connection:
                connection.execute(text('SELECT 1'))

            role_specs = [
                (1, 'patient'),
                (2, 'receptionist'),
                (3, 'doctor'),
                (4, 'administrator'),
            ]
            roles = {}
            password_hash = generate_password_hash(password)
            for role_id, role_name in role_specs:
                role = db.session.get(Role, role_id)
                if role is None:
                    role = Role(role_id=role_id, role_name=role_name)
                    db.session.add(role)
                roles[role_name] = role
            db.session.flush()

            account_specs = [
                ('patient@example.invalid', 'Demo Patient', 'patient'),
                ('patient2@example.invalid', 'Demo Patient Two', 'patient'),
                ('reception@example.invalid', 'Demo Receptionist', 'receptionist'),
                ('doctor@example.invalid', 'Demo Doctor', 'doctor'),
                ('doctor2@example.invalid', 'Demo Doctor Two', 'doctor'),
                ('admin@example.invalid', 'Demo Administrator', 'administrator'),
            ]
            users = {}
            for email, name, role_name in account_specs:
                user = User.query.filter_by(email=email).one_or_none()
                if user is None:
                    user = User(
                        role=roles[role_name],
                        name=name,
                        email=email,
                        password_hash=password_hash,
                        active=True,
                    )
                    db.session.add(user)
                else:
                    user.role = roles[role_name]
                    user.name = name
                    user.password_hash = password_hash
                    user.active = True
                users[email] = user
            db.session.flush()

            for email, patient_name in [
                ('patient@example.invalid', 'Demo Patient'),
                ('patient2@example.invalid', 'Demo Patient Two'),
            ]:
                user = users[email]
                if user.patient is None:
                    db.session.add(Patient(user=user, contact_number=None))

            for email, specialisation in [
                ('doctor@example.invalid', 'General Practice'),
                ('doctor2@example.invalid', 'Family Medicine'),
            ]:
                user = users[email]
                if user.doctor is None:
                    db.session.add(Doctor(user=user, specialisation=specialisation))
            db.session.flush()

            first_slot = datetime.now(timezone.utc).replace(second=0, microsecond=0) + timedelta(days=1)
            first_slot = first_slot.replace(hour=9, minute=0)
            for doctor in Doctor.query.order_by(Doctor.doctor_id).all():
                for offset in (0, 30, 60, 90):
                    start_at = first_slot + timedelta(minutes=offset)
                    end_at = start_at + timedelta(minutes=30)
                    existing = Slot.query.filter_by(
                        doctor_id=doctor.doctor_id,
                        start_at=start_at,
                    ).one_or_none()
                    if existing is None:
                        db.session.add(
                            Slot(
                                doctor_id=doctor.doctor_id,
                                start_at=start_at,
                                end_at=end_at,
                            )
                        )

            db.session.commit()
    except OperationalError as error:
        print('Seed cancelled: Railway MySQL connection failed.', file=sys.stderr)
        raise SystemExit(1) from error

    print('Seed complete: 6 active fictional accounts and 2 doctors with future slots.')


if __name__ == '__main__':
    main()
