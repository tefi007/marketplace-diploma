"""Подключение к PostgreSQL."""

import os
import psycopg2

# Параметры берём из переменных окружения, чтобы не хранить пароль в коде.
# Локально удобно задать их в .env или прямо в системе.
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 5432)),
    "dbname": os.getenv("DB_NAME", "marketplace"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
}


def get_connection():
    """Открывает новое соединение с базой."""
    return psycopg2.connect(**DB_CONFIG)


def ensure_database():
    """Создаёт базу marketplace, если её ещё нет."""
    config = {**DB_CONFIG, "dbname": "postgres"}
    conn = psycopg2.connect(**config)
    try:
        conn.autocommit = True  # CREATE DATABASE не работает внутри транзакции
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT 1 FROM pg_database WHERE datname = %s",
                (DB_CONFIG["dbname"],),
            )
            if not cursor.fetchone():
                cursor.execute(f'CREATE DATABASE "{DB_CONFIG["dbname"]}"')
                print(f"База {DB_CONFIG['dbname']} создана")
    finally:
        conn.close()
