"""Endpoints de autenticación: registro, login y 'quién soy'."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.database import engine
from app.schemas import Token, UsuarioLogin, UsuarioRegistro, UsuarioSalida
from app.seguridad import crear_token, hashear_password, usuario_actual, verificar_password

router = APIRouter(prefix="/api/auth", tags=["Autenticación"])


@router.post("/registro", response_model=UsuarioSalida, status_code=201)
def registro(datos: UsuarioRegistro):
    email = datos.email.lower()
    try:
        # engine.begin() abre una transacción y hace commit al salir del bloque
        with engine.begin() as conexion:
            resultado = conexion.execute(
                text(
                    "INSERT INTO usuarios (nombre, email, password_hash) "
                    "VALUES (:nombre, :email, :password_hash)"
                ),
                {
                    "nombre": datos.nombre,
                    "email": email,
                    "password_hash": hashear_password(datos.password),
                },
            )
            nuevo_id = resultado.lastrowid
    except IntegrityError:
        # El email es UNIQUE en la base de datos: si ya existe, falla el INSERT
        raise HTTPException(status_code=409, detail="Ya existe un usuario con ese email")

    return {"id": nuevo_id, "nombre": datos.nombre, "email": email}


@router.post("/login", response_model=Token)
def login(datos: UsuarioLogin):
    with engine.connect() as conexion:
        fila = conexion.execute(
            text("SELECT id, password_hash FROM usuarios WHERE email = :email"),
            {"email": datos.email.lower()},
        ).mappings().first()

    # Mismo mensaje si falla el email o la contraseña: así no revelamos qué emails existen
    if fila is None or not verificar_password(datos.password, fila["password_hash"]):
        raise HTTPException(status_code=401, detail="Email o contraseña incorrectos")

    return {"access_token": crear_token(fila["id"]), "token_type": "bearer"}


@router.get("/yo", response_model=UsuarioSalida)
def quien_soy(usuario: dict = Depends(usuario_actual)):
    return usuario
