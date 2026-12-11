from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from config import Config

db = SQLAlchemy()
migrate = Migrate()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    if not app.config.get('SQLALCHEMY_DATABASE_URI'):
        raise RuntimeError(
            'Database is not configured. Set MYSQL_PUBLIC_URL or DB_HOST, DB_NAME and DB_USER in backend/.env.'
        )
    db.init_app(app)
    migrate.init_app(app, db)
    from app import models as _models  # Register ORM mappings for migrations and metadata.
    app.config.setdefault('SESSION_COOKIE_NAME', 'smartcare_session')
    app.config.setdefault('SESSION_COOKIE_HTTPONLY', True)
    app.config.setdefault('SESSION_COOKIE_SAMESITE', 'Lax')
    app.config.setdefault('SESSION_COOKIE_SECURE', app.config.get('COOKIE_SECURE', False))
    app.config.setdefault('CSRF_COOKIE_NAME', 'smartcare_csrf')
    app.config.setdefault('CSRF_HEADER_NAME', 'X-CSRF-Token')
    app.config.setdefault('SESSION_TTL_MINUTES', 480)
    app.config.setdefault('LOGIN_RATE_LIMIT', 5)
    app.config.setdefault('LOGIN_RATE_WINDOW_SECONDS', 900)
    app.config.setdefault('CLINIC_TIMEZONE', 'Asia/Kathmandu')
    app.config.setdefault('CLINIC_OPEN_TIME', '09:00')
    app.config.setdefault('CLINIC_CLOSE_TIME', '17:00')
    app.config.setdefault('CLINIC_OPERATING_DAYS', (0, 1, 2, 3, 4))
    app.config.setdefault('APPOINTMENT_SLOT_MINUTES', 30)
    app.config.setdefault('REMINDER_LEAD_HOURS', 24)
    if (
        isinstance(app.config['REMINDER_LEAD_HOURS'], bool)
        or not isinstance(app.config['REMINDER_LEAD_HOURS'], int)
        or app.config['REMINDER_LEAD_HOURS'] < 1
    ):
        raise ValueError('REMINDER_LEAD_HOURS must be a positive integer.')
    from app.schedule_policy import load_schedule_policy
    load_schedule_policy(app.config)

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Resource not found'}}), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Internal server error'}}), 500
    @app.errorhandler(401)
    def unauthorized(e):
        return jsonify({'error': {'code': 'UNAUTHORIZED', 'message': 'Authentication required'}}), 401
    @app.errorhandler(403)
    def forbidden(e):
        return jsonify({'error': {'code': 'FORBIDDEN', 'message': 'You are not allowed to perform this action'}}), 403
    @app.errorhandler(422)
    def unprocessable(e):
        return jsonify({'error': {'code': 'VALIDATION_ERROR', 'message': 'Invalid input'}}), 422

    from app.controllers.health import health_bp
    app.register_blueprint(health_bp)
    from app.controllers.auth import auth_bp
    app.register_blueprint(auth_bp)
    from app.controllers.patients import patients_bp
    app.register_blueprint(patients_bp)
    from app.controllers.doctors import doctors_bp
    app.register_blueprint(doctors_bp)
    from app.controllers.slots import slots_bp
    app.register_blueprint(slots_bp)
    from app.controllers.appointments import appointments_bp
    app.register_blueprint(appointments_bp)
    from app.controllers.arrivals import arrivals_bp
    app.register_blueprint(arrivals_bp)
    from app.controllers.queue import queue_bp
    app.register_blueprint(queue_bp)

    return app
