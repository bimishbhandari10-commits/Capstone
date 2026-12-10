import ssl
import sys

from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app import create_app, db


def main() -> None:
    app = create_app()
    try:
        with app.app_context(), db.engine.connect() as connection:
            version = connection.scalar(text('SELECT VERSION()'))
            result = connection.scalar(text('SELECT 1'))
    except OperationalError as error:
        original_error = error.orig
        if isinstance(original_error, (ssl.SSLCertVerificationError, ssl.SSLError)):
            print(
                f'TLS certificate verification failed: {original_error}. '
                'Check DB_SSL_CA and the database server certificate.',
                file=sys.stderr,
            )
        else:
            print(
                'MySQL connection failed. Check MYSQL_PUBLIC_URL, network, and TLS settings in backend/.env; '
                'connection details were not printed.',
                file=sys.stderr,
            )
        raise SystemExit(1) from None

    if version is None or result != 1:
        raise RuntimeError('MySQL read-only connection checks returned unexpected results.')

    print(f'SELECT VERSION(): {version}')
    print(f'SELECT 1: {result}')


if __name__ == '__main__':
    main()
