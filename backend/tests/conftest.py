import pytest
from app import create_app
from config import Config


class TestConfig:
    SECRET_KEY = 'test-only'
    SQLALCHEMY_DATABASE_URI = Config.SQLALCHEMY_DATABASE_URI
    SQLALCHEMY_ENGINE_OPTIONS = Config.SQLALCHEMY_ENGINE_OPTIONS
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    TESTING = True

@pytest.fixture
def client():
    app = create_app(TestConfig)
    with app.test_client() as client:
        yield client
