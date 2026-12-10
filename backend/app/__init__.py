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

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Resource not found'}}), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({'error': {'code': 'SERVER_ERROR', 'message': 'Internal server error'}}), 500

    from app.controllers.health import health_bp
    app.register_blueprint(health_bp)

    return app
