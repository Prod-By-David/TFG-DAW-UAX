# Despliegue en Render

## Qué se despliega

| Servicio | Tipo en Render | Plan |
|---|---|---|
| `safetrip-db` (MySQL 8.4) | Servicio privado con disco de 1 GB | De pago |
| `safetrip-api` (FastAPI) | Web service | Gratuito |
| `safetrip-web` (Nginx + Vue) | Web service | Gratuito |

**Coste** (consultado el 27/12/2026, comprobar en render.com/pricing antes de crear): el servicio privado
desde 7 $/mes y el disco 0,25 $ por GB al mes.

**Plan gratuito:** un servicio se duerme tras 15 minutos sin visitas y tarda en torno a un minuto en despertar.
Aquí hay dos (web y API). **Antes de la defensa, abre la aplicación unos minutos antes.**

## Pasos

1. Sube el proyecto a la rama `main` de GitHub y comprueba que la pestaña **Actions** está en verde.
2. En Render: **New > Blueprint**, elige el repositorio. Render leerá `render.yaml`.
3. Cuando pida `BACKEND_URL`, escribe `https://safetrip-api.onrender.com`. Aplica y añade el método de pago.
4. Abre el servicio `safetrip-api` y mira su URL real. Si Render le ha añadido un sufijo, corrige
   `BACKEND_URL` en `safetrip-web > Environment` y guarda.
5. Abre la URL de `safetrip-web`.
6. Prueba todo desde `backend`: `python -m tests.integracion https://URL-DE-safetrip-web`
   (crea un par de usuarios de prueba en la base de datos).

## Despliegue continuo

`push` a `main` -> GitHub Actions (pruebas unitarias e integración) -> si todo pasa, Render despliega
la API y la web (`autoDeployTrigger: checksPass`). La base de datos no se redespliega sola.

## Cambios en la base de datos

Los scripts de `database/` solo se ejecutan cuando el disco está vacío. Un cambio de esquema posterior hay que
aplicarlo a mano (Shell del servicio `safetrip-db` y cliente `mysql`) o borrar el servicio y crearlo de nuevo.

## Al terminar

Borra `safetrip-db` cuando ya no lo necesites, para que no siga cobrando.
