"""Conexión a la base de datos MySQL.

Los datos de conexión llegan por variables de entorno
(las define docker-compose a partir del archivo .env).
"""
import os
from urllib.parse import quote_plus

from sqlalchemy import create_engine

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "safetrip")
DB_USER = os.getenv("DB_USER", "safetrip_user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")

# quote_plus por si la contraseña lleva caracteres raros (@, /, etc.)
DATABASE_URL = (
    f"mysql+pymysql://{DB_USER}:{quote_plus(DB_PASSWORD)}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"
)

# pool_pre_ping comprueba que la conexión sigue viva antes de usarla
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
