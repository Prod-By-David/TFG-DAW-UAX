# SafeTrip

Plataforma web (PWA) para el mantenimiento preventivo, la inspección pre-viaje
y la sostenibilidad de vehículos. PFC del CFGS DAW - UAX.

**Autor:** David Bravo Bravo · **Tutor:** Julián del Castillo Pintado

## Estructura

```
safetrip/
├── backend/      API REST en Python (FastAPI)
├── frontend/     Aplicación web en Vue 3 + Vite
├── database/     Scripts SQL (esquema + datos iniciales)
├── docs/         Documentación y registro de fuentes
├── docker-compose.yml
└── .env.example
```

## Arrancar el entorno de desarrollo

1. Copia `.env.example` como `.env` y cambia las contraseñas y el `JWT_SECRET`.
2. Ejecuta: `docker compose up --build`
3. Comprueba:
   - http://localhost:8000/api/health
   - http://localhost:8000/api/parametros
   - http://localhost:8000/docs (documentación automática de FastAPI)
   - **http://localhost:5173** (la aplicación web; la primera vez tarda en instalar dependencias)

## Probar la autenticación (desde /docs)

1. `POST /api/auth/registro` con nombre, email y contraseña (mínimo 8 caracteres).
2. `POST /api/auth/login` con email y contraseña: devuelve un `access_token`.
3. Pulsa **Authorize** (arriba a la derecha), pega el token y prueba `GET /api/auth/yo`.

> Los scripts de `database/` solo se ejecutan la primera vez que se crea la base de datos.
> Si cambias el esquema y quieres empezar de cero: `docker compose down -v` y vuelve a arrancar.

## Probar el garaje (desde /docs, ya autenticado)

1. `POST /api/vehiculos` para crear un coche o una moto.
2. `GET /api/vehiculos`: cada vehículo incluye el estado de su ITV.
3. `POST /api/vehiculos/{id}/mantenimientos` con `tipo_codigo` = `ITV` para registrar la última ITV y ver cómo cambia la próxima fecha.

## Probar el wizard de inspección

1. `GET /api/vehiculos/{id}/wizard`: lista de comprobaciones para ese vehículo.
2. `POST /api/vehiculos/{id}/inspecciones`: guarda el chequeo y devuelve el resultado global y el impacto en consumo y CO₂.
3. `GET /api/vehiculos/{id}/inspecciones`: historial.

> El vehículo debe tener la presión recomendada (delantera y trasera) para poder medir presiones.

## Probar la gamificación

- `POST /api/vehiculos/{id}/inspecciones` devuelve ahora `desglose_puntos` y `logros_nuevos`.
- `GET /api/gamificacion/resumen`: puntos, nivel, racha y logros del usuario.
- El diseño está en [docs/gamificacion.md](docs/gamificacion.md).

## Pantallas de la aplicación (http://localhost:5173)

- **Garaje:** vehículos, estado de la ITV, nivel y racha.
- **Ficha del vehículo:** registrar y borrar mantenimientos (incluida la ITV) e historial de chequeos.
- **Chequeo:** asistente por categorías y pantalla de resultado con puntos, logros e impacto en consumo y CO₂.

## Pruebas automáticas

Desde la carpeta `backend` (solo hace falta Python):

```
python -m tests.test_itv
python -m tests.test_consumo
python -m tests.test_gamificacion
python -m tests.test_mantenimiento
python -m tests.test_estadisticas
```

## Prueba de integración

Con el entorno levantado, desde `backend`: `python -m tests.integracion`
(recorre registro, garaje, ITV, chequeo, consumo, puntos y permisos).

## Producción (Nginx)

```
docker compose -f docker-compose.prod.yml up -d --build
```

Aplicación en http://localhost:8080. Es también donde se puede probar la PWA (instalar la app).
En un servidor real hace falta HTTPS para poder instalarla.

## Despliegue en la nube

Render, con `render.yaml`. Guía en [docs/despliegue.md](docs/despliegue.md).

## Integración continua

`.github/workflows/ci.yml` ejecuta en cada push las pruebas unitarias, construye el stack de producción
y pasa la prueba de integración.

## Fuentes de los datos de cálculo

Ver [docs/fuentes.md](docs/fuentes.md).
