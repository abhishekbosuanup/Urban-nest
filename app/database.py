import os
from pathlib import Path
import pymysql
from dotenv import load_dotenv
from pymysql.cursors import DictCursor

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


class DatabaseUnavailableError(Exception):
    """Raised when UrbanNest cannot read its database settings or connect to MySQL."""


def get_db():
    """Return a raw PyMySQL connection; callers must close it."""
    # MariaDB/XAMPP development installs commonly use a password-free local root user.
    # DB_PASSWORD is therefore optional, while the connection details remain required.
    required = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER")
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise DatabaseUnavailableError("Missing database environment variables.")
    try:
        return pymysql.connect(
            host=os.environ["DB_HOST"],
            port=int(os.environ["DB_PORT"]),
            user=os.environ["DB_USER"],
            password=os.getenv("DB_PASSWORD", ""),
            database=os.environ["DB_NAME"],
            cursorclass=DictCursor,
            autocommit=False,
            charset="utf8mb4",
        )
    except pymysql.MySQLError as exc:
        raise DatabaseUnavailableError("Could not connect to MySQL.") from exc
