import ssl

import pytest
from sqlalchemy.engine import make_url

from app import create_app
from config import build_database_settings, build_test_database_settings


def test_local_database_settings_use_pymysql_without_tls():
    database_uri, engine_options = build_database_settings(
        {
            'DB_HOST': '127.0.0.1',
            'DB_PORT': '3307',
            'DB_NAME': 'smartcare',
            'DB_USER': 'smartcare_dev',
            'DB_PASSWORD': '',
            'DB_SSL': 'false',
        }
    )

    assert database_uri is not None
    url = make_url(database_uri)
    assert url.drivername == 'mysql+pymysql'
    assert url.host == '127.0.0.1'
    assert url.port == 3307
    assert url.database == 'smartcare'
    assert url.query['charset'] == 'utf8mb4'
    assert 'ssl' not in engine_options['connect_args']


def test_railway_public_url_forces_verified_tls():
    database_uri, engine_options = build_database_settings(
        {
            'MYSQL_PUBLIC_URL': 'mysql://user@tcp.example.invalid:34567/railway',
            'DB_SSL': 'false',
        }
    )

    assert database_uri is not None
    url = make_url(database_uri)
    tls_context = engine_options['connect_args']['ssl']
    assert url.drivername == 'mysql+pymysql'
    assert url.host == 'tcp.example.invalid'
    assert url.database == 'railway'
    assert isinstance(tls_context, ssl.SSLContext)
    assert tls_context.verify_mode == ssl.CERT_REQUIRED
    assert tls_context.check_hostname is True
    assert tls_context.minimum_version == ssl.TLSVersion.TLSv1_2


def test_database_url_scheme_is_normalized_to_pymysql():
    database_uri, _ = build_database_settings(
        {'DATABASE_URL': 'mysql://user@localhost/smartcare'}
    )

    assert database_uri is not None
    assert make_url(database_uri).drivername == 'mysql+pymysql'


def test_missing_database_settings_do_not_fall_back_to_sqlite():
    database_uri, _ = build_database_settings({})

    assert database_uri is None


def test_partial_local_database_settings_report_missing_names_without_values():
    with pytest.raises(ValueError, match='DB_NAME/MYSQLDATABASE') as error:
        build_database_settings(
            {
                'DB_HOST': 'localhost',
                'DB_USER': 'smartcare_dev',
                'DB_PASSWORD': 'redaction-sentinel',
            }
        )

    assert 'redaction-sentinel' not in str(error.value)


def test_test_database_cannot_share_remote_application_server():
    with pytest.raises(ValueError, match='must not point to the application database'):
        build_test_database_settings(
            {
                'MYSQL_PUBLIC_URL': 'mysql://app@remote.example.invalid:3306/smartcare',
                'TEST_DATABASE_URL': 'mysql://test@remote.example.invalid:3306/smartcare_test',
            }
        )


def test_app_factory_rejects_missing_database_configuration():
    class MissingDatabaseConfig:
        SQLALCHEMY_DATABASE_URI = None

    with pytest.raises(RuntimeError, match='Database is not configured'):
        create_app(MissingDatabaseConfig)
