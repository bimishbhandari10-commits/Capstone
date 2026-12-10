# Database baseline

The reference schema targets MySQL 8.4 / InnoDB and contains 12 tables, matching PRD
section 7: roles, users, patients, doctors, slots, appointments, reservations, queue,
daily_queue_counters, notifications, audit_logs and sessions. The previous “11
tables” count was a documentation error.

The SQL files are historical baseline/reference material. Alembic migrations are
the planned runtime schema authority; do not run the scripts against an unknown or
shared database. The schema and seed are not repeatable on an existing populated
database. The seed accounts are disabled and have no usable passwords.

The schema includes a composite reservation foreign key to ensure the appointment
and slot match. Keep it along with the unique composite key on appointments. The
seed's 30-minute interval is synthetic sample data, not an approved clinic policy.
See `docs/DATABASE.md` for current connection and migration requirements.

Expected reference seed: four roles, four disabled users, one patient, one doctor,
two slots, one booked appointment, one reservation, one pending notification, and
no queue entries. The SQL has not been applied to a MySQL server.
