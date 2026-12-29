"""Seguridad: contraseñas (bcrypt) y sesiones (JWT).

- La contraseña nunca se guarda: se guarda su hash.
- Al hacer login se entrega un token JWT firmado con una clave secreta.
- El cliente envía ese token en cada petición protegida:
      Authorization: Bearer <token>
"""
import os
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import text

from app.database import engine

# Si falta JWT_SECRET en el .env, la API no arranca (mejor eso que usar una clave débil)
JWT_SECRET = os.environ["JWT_SECRET"]
JWT_ALGORITMO = "HS256"
MINUTOS_VALIDEZ_TOKEN = 60

esquema_bearer = HTTPBearer(auto_error=False)


def _a_bytes(password: str) -> bytes:
    # bcrypt solo admite 72 bytes, por eso se recorta
    return password.encode("utf-8")[:72]


def hashear_password(password: str) -> str:
    return bcrypt.hashpw(_a_bytes(password), bcrypt.gensalt()).decode("utf-8")


def verificar_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(_a_bytes(password), password_hash.encode("utf-8"))


def crear_token(usuario_id: int) -> str:
    caduca = datetime.now(timezone.utc) + timedelta(minutes=MINUTOS_VALIDEZ_TOKEN)
    # "sub" (subject) = a quién pertenece el token; "exp" = cuándo caduca
    datos = {"sub": str(usuario_id), "exp": caduca}
    return jwt.encode(datos, JWT_SECRET, algorithm=JWT_ALGORITMO)


def usuario_actual(
    credenciales: HTTPAuthorizationCredentials | None = Depends(esquema_bearer),
) -> dict:
    """Dependencia para proteger endpoints: devuelve el usuario del token
    o responde 401 si el token falta, es inválido o ha caducado."""
    error = HTTPException(
        status_code=401,
        detail="Token no válido o caducado",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credenciales is None:
        raise error

    try:
        datos = jwt.decode(credenciales.credentials, JWT_SECRET, algorithms=[JWT_ALGORITMO])
        usuario_id = int(datos["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise error

    with engine.connect() as conexion:
        fila = conexion.execute(
            text("SELECT id, nombre, email FROM usuarios WHERE id = :id"),
            {"id": usuario_id},
        ).mappings().first()

    if fila is None:
        raise error
    return dict(fila)
