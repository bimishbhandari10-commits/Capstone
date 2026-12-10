from datetime import date, datetime
from enum import Enum

from sqlalchemy import (
    Boolean,
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    Enum as SqlEnum,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    JSON,
    String,
    text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db


class AppointmentStatus(str, Enum):
    BOOKED = 'BOOKED'
    CANCELLED = 'CANCELLED'
    NO_SHOW = 'NO_SHOW'
    CHECKED_IN = 'CHECKED_IN'
    IN_CONSULTATION = 'IN_CONSULTATION'
    COMPLETED = 'COMPLETED'


class QueueState(str, Enum):
    WAITING = 'WAITING'
    CALLED = 'CALLED'
    SERVING = 'SERVING'
    SKIPPED = 'SKIPPED'
    CANCELLED = 'CANCELLED'
    COMPLETED = 'COMPLETED'


class NotificationType(str, Enum):
    CONFIRMATION = 'CONFIRMATION'
    REMINDER = 'REMINDER'


class NotificationStatus(str, Enum):
    PENDING = 'PENDING'
    DELIVERED = 'DELIVERED'
    SUPPRESSED = 'SUPPRESSED'


class Role(db.Model):
    __tablename__ = 'roles'

    role_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    role_name: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)

    users: Mapped[list['User']] = relationship(back_populates='role')


class User(db.Model):
    __tablename__ = 'users'

    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    role_id: Mapped[int] = mapped_column(ForeignKey('roles.role_id'), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text('TRUE'))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
        server_default=text('CURRENT_TIMESTAMP'),
    )

    role: Mapped['Role'] = relationship(back_populates='users')
    patient: Mapped['Patient | None'] = relationship(back_populates='user', uselist=False)
    doctor: Mapped['Doctor | None'] = relationship(back_populates='user', uselist=False)
    sessions: Mapped[list['Session']] = relationship(back_populates='user')
    audit_logs: Mapped[list['AuditLog']] = relationship(back_populates='user')


class Patient(db.Model):
    __tablename__ = 'patients'

    patient_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('users.user_id'), unique=True, nullable=False)
    contact_number: Mapped[str | None] = mapped_column(String(30))

    user: Mapped['User'] = relationship(back_populates='patient')
    appointments: Mapped[list['Appointment']] = relationship(back_populates='patient')


class Doctor(db.Model):
    __tablename__ = 'doctors'

    doctor_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('users.user_id'), unique=True, nullable=False)
    specialisation: Mapped[str] = mapped_column(String(100), nullable=False)

    user: Mapped['User'] = relationship(back_populates='doctor')
    slots: Mapped[list['Slot']] = relationship(back_populates='doctor')
    queue_entries: Mapped[list['Queue']] = relationship(back_populates='doctor')


class Slot(db.Model):
    __tablename__ = 'slots'
    __table_args__ = (
        UniqueConstraint('doctor_id', 'start_at', name='uq_slots_doctor_start'),
        CheckConstraint('end_at > start_at', name='ck_slots_end_after_start'),
    )

    slot_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    doctor_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('doctors.doctor_id'), nullable=False)
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    doctor: Mapped['Doctor'] = relationship(back_populates='slots')
    appointments: Mapped[list['Appointment']] = relationship(back_populates='slot')
    reservation: Mapped['Reservation | None'] = relationship(
        back_populates='slot',
        uselist=False,
        overlaps='appointment,reservation',
    )


class Appointment(db.Model):
    __tablename__ = 'appointments'
    __table_args__ = (
        UniqueConstraint('appointment_id', 'slot_id', name='uq_appointments_id_slot'),
        Index('ix_appointments_status', 'status'),
    )

    appointment_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('patients.patient_id'), nullable=False)
    slot_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('slots.slot_id'), nullable=False)
    status: Mapped[AppointmentStatus] = mapped_column(
        SqlEnum(AppointmentStatus, native_enum=True, values_callable=lambda enum: [item.value for item in enum]),
        nullable=False,
        default=AppointmentStatus.BOOKED,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
        server_default=text('CURRENT_TIMESTAMP'),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        server_default=text('CURRENT_TIMESTAMP'),
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    patient: Mapped['Patient'] = relationship(back_populates='appointments')
    slot: Mapped['Slot'] = relationship(back_populates='appointments')
    reservation: Mapped['Reservation | None'] = relationship(
        back_populates='appointment',
        uselist=False,
        overlaps='slot,reservation',
    )
    queue_entry: Mapped['Queue | None'] = relationship(back_populates='appointment', uselist=False)
    notifications: Mapped[list['Notification']] = relationship(back_populates='appointment')


class Reservation(db.Model):
    __tablename__ = 'reservations'

    slot_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    appointment_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)

    __table_args__ = (
        ForeignKeyConstraint(
            ['slot_id'],
            ['slots.slot_id'],
            name='fk_reservations_slot',
        ),
        ForeignKeyConstraint(
            ['appointment_id', 'slot_id'],
            ['appointments.appointment_id', 'appointments.slot_id'],
            name='fk_reservations_appointment_slot',
        ),
    )

    slot: Mapped['Slot'] = relationship(back_populates='reservation', overlaps='reservation')
    appointment: Mapped['Appointment'] = relationship(back_populates='reservation', overlaps='reservation,slot')


class Queue(db.Model):
    __tablename__ = 'queue'
    __table_args__ = (
        UniqueConstraint('doctor_id', 'clinic_date', 'token_number', name='uq_queue_doctor_date_token'),
        CheckConstraint('token_number > 0', name='ck_queue_token_positive'),
        Index('ix_queue_doctor_date_state', 'doctor_id', 'clinic_date', 'state'),
    )

    queue_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    appointment_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('appointments.appointment_id'), unique=True, nullable=False)
    doctor_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('doctors.doctor_id'), nullable=False)
    clinic_date: Mapped[date] = mapped_column(Date, nullable=False)
    token_number: Mapped[int] = mapped_column(Integer, nullable=False)
    state: Mapped[QueueState] = mapped_column(
        SqlEnum(QueueState, native_enum=True, values_callable=lambda enum: [item.value for item in enum]),
        nullable=False,
        default=QueueState.WAITING,
    )
    check_in_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    called_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    service_start_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    appointment: Mapped['Appointment'] = relationship(back_populates='queue_entry')
    doctor: Mapped['Doctor'] = relationship(back_populates='queue_entries')


class DailyQueueCounter(db.Model):
    __tablename__ = 'daily_queue_counters'

    doctor_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('doctors.doctor_id'), primary_key=True)
    clinic_date: Mapped[date] = mapped_column(Date, primary_key=True)
    next_token: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class Notification(db.Model):
    __tablename__ = 'notifications'
    __table_args__ = (
        Index('ix_notifications_status_due_at', 'status', 'due_at'),
    )

    notification_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    appointment_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('appointments.appointment_id'), nullable=False)
    event_key: Mapped[str] = mapped_column(String(190), unique=True, nullable=False)
    type: Mapped[NotificationType] = mapped_column(
        SqlEnum(NotificationType, native_enum=True, values_callable=lambda enum: [item.value for item in enum]),
        nullable=False,
    )
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[NotificationStatus] = mapped_column(
        SqlEnum(NotificationStatus, native_enum=True, values_callable=lambda enum: [item.value for item in enum]),
        nullable=False,
        default=NotificationStatus.PENDING,
    )
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    appointment: Mapped['Appointment'] = relationship(back_populates='notifications')


class AuditLog(db.Model):
    __tablename__ = 'audit_logs'

    log_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey('users.user_id'))
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(80), nullable=False)
    resource_id: Mapped[int | None] = mapped_column(BigInteger)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
        server_default=text('CURRENT_TIMESTAMP'),
    )
    audit_metadata: Mapped[dict | None] = mapped_column('metadata', JSON)

    user: Mapped['User | None'] = relationship(back_populates='audit_logs')


class Session(db.Model):
    __tablename__ = 'sessions'

    session_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('users.user_id'), nullable=False)
    expiry: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped['User'] = relationship(back_populates='sessions')
