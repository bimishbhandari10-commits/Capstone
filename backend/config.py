import os
import ssl
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR / '.env', override=False)

def _operating_days(value: str) -> tuple[int, ...]:
    try:
        return tuple(int(day.strip()) for day in value.split(',') if day.strip())
    except ValueError:
        raise ValueError('CLINIC_OPERATING_DAYS must contain weekday numbers from 0 to 6.') from None


def _environment(environ: Mapping[str, str] | None) -> Mapping[str, str]:
    return os.environ if environ is None else environ


def _parse_mysql_url(raw_url: str, variable_name: str) -> URL:
    try:
        url = make_url(raw_url)
    except ArgumentError:
        raise ValueError(f'{variable_name} must be a valid MySQL URL.') from None

    if url.drivername == 'mysql':
        url = url.set(drivername='mysql+pymysql')
    elif url.drivername != 'mysql+pymysql':
        raise ValueError(f'{variable_name} must use mysql:// or mysql+pymysql://.')

    if not url.host or not url.database:
        raise ValueError(f'{variable_name} must include a host and database name.')

    if 'charset' not in url.query:
        url = url.update_query_dict({'charset': 'utf8mb4'})
    return url


def _ssl_enabled(value: str) -> bool:
    normalized = value.strip().lower()
    if normalized in {'1', 'true', 'yes', 'on'}:
        return True
    if normalized in {'', '0', 'false', 'no', 'off'}:
        return False
    raise ValueError('DB_SSL must be set to true or false.')


def _ssl_verify_enabled(value: str) -> bool:
    normalized = value.strip().lower()
    if normalized in {'1', 'true', 'yes', 'on'}:
        return True
    if normalized in {'', '0', 'false', 'no', 'off'}:
        return False
    raise ValueError('DB_SSL_VERIFY must be set to true or false.')


def _ssl_context(
    environ: Mapping[str, str],
    ca_variable: str = 'DB_SSL_CA',
    verify_enabled: bool = True,
) -> ssl.SSLContext:
    ca_file = environ.get(ca_variable, '').strip()
    ca_path: Path | None = None
    if ca_file:
        ca_path = Path(ca_file)
        if not ca_path.is_absolute():
            ca_path = BACKEND_DIR / ca_path
        if not ca_path.is_file():
            raise ValueError(f'{ca_variable} must point to an existing PEM CA certificate.')

    try:
        context = ssl.create_default_context(cafile=str(ca_path) if ca_path else None)
    except (OSError, ssl.SSLError, ValueError) as exc:
        raise ValueError(
            f'Could not load the TLS CA certificate configured by {ca_variable}: {exc}'
        ) from None

    context.check_hostname = verify_enabled
    context.verify_mode = ssl.CERT_REQUIRED if verify_enabled else ssl.CERT_NONE
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context


def build_database_settings(
    environ: Mapping[str, str] | None = None,
) -> tuple[str | None, dict[str, Any]]:
    variables = _environment(environ)
    public_url = variables.get('MYSQL_PUBLIC_URL', '').strip()
    database_url = variables.get('DATABASE_URL', '').strip()
    railway_url = variables.get('MYSQL_URL', '').strip()
    raw_url = public_url or database_url or railway_url

    engine_options: dict[str, Any] = {
        'pool_pre_ping': True,
        'connect_args': {'connect_timeout': 10},
    }

    if raw_url:
        variable_name = (
            'MYSQL_PUBLIC_URL'
            if public_url
            else 'DATABASE_URL'
            if database_url
            else 'MYSQL_URL'
        )
        url = _parse_mysql_url(raw_url, variable_name)
        cloud_public_connection = bool(public_url)
    else:
        host = variables.get('DB_HOST', '').strip() or variables.get('MYSQLHOST', '').strip()
        database = variables.get('DB_NAME', '').strip() or variables.get('MYSQLDATABASE', '').strip()
        username = variables.get('DB_USER', '').strip() or variables.get('MYSQLUSER', '').strip()
        password = variables.get('DB_PASSWORD', '') or variables.get('MYSQLPASSWORD', '')
        port_text = variables.get('DB_PORT', '').strip() or variables.get('MYSQLPORT', '').strip()

        if not any((host, database, username, password, port_text)):
            return None, engine_options

        missing = [
            name
            for name, value in (
                ('DB_HOST/MYSQLHOST', host),
                ('DB_NAME/MYSQLDATABASE', database),
                ('DB_USER/MYSQLUSER', username),
            )
            if not value
        ]
        if missing:
            raise ValueError(f'Database configuration is incomplete; set {", ".join(missing)}.')

        try:
            port = int(port_text or '3306')
        except ValueError:
            raise ValueError('DB_PORT/MYSQLPORT must be an integer.') from None
        if not 1 <= port <= 65535:
            raise ValueError('DB_PORT/MYSQLPORT must be between 1 and 65535.')

        url = URL.create(
            'mysql+pymysql',
            username=username,
            password=password or None,
            host=host,
            port=port,
            database=database,
            query={'charset': 'utf8mb4'},
        )
        cloud_public_connection = False

    ssl_required = cloud_public_connection or _ssl_enabled(variables.get('DB_SSL', 'false'))
    if ssl_required:
        verify_enabled = _ssl_verify_enabled(
            variables.get(
                'DB_SSL_VERIFY',
                'true' if cloud_public_connection else 'false',
            )
        )
        engine_options['connect_args']['ssl'] = _ssl_context(
            variables,
            verify_enabled=verify_enabled,
        )

    return url.render_as_string(hide_password=False), engine_options


def _same_server(first: URL, second: URL) -> bool:
    first_host = (first.host or '').lower().rstrip('.')
    second_host = (second.host or '').lower().rstrip('.')
    loopback_hosts = {'localhost', '127.0.0.1', '::1'}
    if first_host in loopback_hosts and second_host in loopback_hosts:
        hosts_match = True
    else:
        hosts_match = first_host == second_host
    return hosts_match and (first.port or 3306) == (second.port or 3306)


def build_test_database_settings(
    environ: Mapping[str, str] | None = None,
) -> tuple[str, dict[str, Any]]:
    variables = _environment(environ)
    raw_test_url = variables.get('TEST_DATABASE_URL', '').strip()

    if raw_test_url:
        test_url = _parse_mysql_url(raw_test_url, 'TEST_DATABASE_URL')
    else:
        test_url = URL.create(
            'mysql+pymysql',
            username='test_runner',
            host='127.0.0.1',
            port=3306,
            database='smartcare_test',
            query={'charset': 'utf8mb4'},
        )

    production_url, _ = build_database_settings(variables)
    if production_url:
        production = _parse_mysql_url(production_url, 'application database configuration')
        if _same_server(test_url, production) and (
            test_url.host not in {'localhost', '127.0.0.1', '::1'}
            or test_url.database == production.database
        ):
            raise ValueError(
                'TEST_DATABASE_URL must not point to the application database server or schema.'
            )

    test_environ = {
        'DATABASE_URL': test_url.render_as_string(hide_password=False),
        'DB_SSL': variables.get('TEST_DB_SSL', 'false'),
        'DB_SSL_CA': variables.get('TEST_DB_SSL_CA', ''),
    }
    configured_url, engine_options = build_database_settings(test_environ)
    if configured_url is None:
        raise RuntimeError('A separate MySQL test database URL is required.')
    return configured_url, engine_options


_DATABASE_URI, _ENGINE_OPTIONS = build_database_settings()


class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret')
    SQLALCHEMY_DATABASE_URI = _DATABASE_URI
    SQLALCHEMY_ENGINE_OPTIONS = _ENGINE_OPTIONS
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_SECURE = os.getenv('COOKIE_SECURE', 'false').strip().lower() in {'1', 'true', 'yes', 'on'}
    CLINIC_TIMEZONE = os.getenv('CLINIC_TIMEZONE', 'Asia/Kathmandu')
    CLINIC_OPEN_TIME = os.getenv('CLINIC_OPEN_TIME', '09:00')
    CLINIC_CLOSE_TIME = os.getenv('CLINIC_CLOSE_TIME', '17:00')
    CLINIC_OPERATING_DAYS = _operating_days(os.getenv('CLINIC_OPERATING_DAYS', '0,1,2,3,4'))
    APPOINTMENT_SLOT_MINUTES = int(os.getenv('APPOINTMENT_SLOT_MINUTES', '30'))
    REMINDER_LEAD_HOURS = int(os.getenv('REMINDER_LEAD_HOURS', '24'))
