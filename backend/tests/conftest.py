import pytest
from app import create_app
from config import build_test_database_settings


_TEST_DATABASE_URI, _TEST_ENGINE_OPTIONS = build_test_database_settings()


class TestConfig:
    SECRET_KEY = 'test-only'
    SQLALCHEMY_DATABASE_URI = _TEST_DATABASE_URI
    SQLALCHEMY_ENGINE_OPTIONS = _TEST_ENGINE_OPTIONS
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    TESTING = True

@pytest.fixture
def client():
    app = create_app(TestConfig)
    with app.test_client() as client:
        yield client
