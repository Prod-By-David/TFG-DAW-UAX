# Diseño de la gamificación de SafeTrip

Este documento recoge el algoritmo tal y como está implementado en
`backend/app/servicios/gamificacion.py` (reglas) y `gamificacion_db.py` (acceso a datos).

## Base teórica

- **Definición (F8):** gamificación = uso de elementos de diseño de juegos en contextos que no son juegos
  (Deterding et al., 2011).
- **Eficacia (F9):** la revisión de Hamari, Koivisto y Sarsa (2014) encuentra efectos mayoritariamente positivos,
  pero dependientes del contexto y del tipo de usuario, y no todos los elementos funcionan igual. Algunos
  participantes rechazaban la competición.
- **Racha mensual (F2):** la recomendación de revisar la presión de los neumáticos al menos una vez al mes.

**Los valores numéricos (puntos, topes, bonus) son decisiones de diseño propias**, no salen de ninguna fuente.
Están todos como constantes al inicio de `servicios/gamificacion.py`.

## Principios de diseño

1. **Se premia el acto de comprobar, no que el resultado sea "ok".** Si no, habría un incentivo a mentir.
   La función que calcula los puntos ni siquiera recibe los estados de los puntos (hay una prueba que lo comprueba).
2. **Solo progreso personal.** No hay ranking entre usuarios ni se pierden puntos al romper una racha.
3. **Todo se deduce de datos ya guardados.** No existe una columna de "puntos totales".

## Puntos por inspección (se guardan en `inspecciones.puntos_ganados`)

| Concepto | Puntos |
|---|---|
| Base por completar una inspección | 10 |
| Completitud: `10 × puntos respondidos / puntos del vehículo` (redondeo .5 hacia arriba) | 0 a 10 |
| Problema resuelto (atención o fallo en la inspección anterior del vehículo y ok ahora) | 5 cada uno, máximo 3 |
| Racha: solo en la primera inspección puntuable de cada mes, `5 × min(meses de racha, 6)` | 5 a 30 |

- Solo puntúa **la primera inspección de cada vehículo por día**. Las demás se guardan con 0 puntos.
- **Racha:** meses naturales consecutivos con al menos una inspección en cualquier vehículo del usuario.
  Sigue viva si este mes aún no hay inspección pero el anterior sí (`racha_en_riesgo = true`).
- **Nivel:** `1 + puntos_totales // 100`, con puntos totales = puntos de inspecciones + bonus de logros.

## Logros (tablas `logros` y `usuarios_logros`)

| Código | Condición | Bonus |
|---|---|---|
| PRIMER_CHEQUEO | El usuario tiene al menos una inspección | +20 |
| RACHA_3_MESES | Racha de 3 meses o más | +50 |
| PRESION_PERFECTA | En una inspección se miden al menos 2 ruedas y todas están ok | +15 |
| GARAJE_DOBLE | El usuario tiene 2 o más vehículos | +10 |

Cada logro se concede una sola vez (clave primaria compuesta en `usuarios_logros`).

## Ejemplo (coche, 19 puntos en el wizard)

| Mes | Situación | Puntos |
|---|---|---|
| 1 | 19 respondidos, un fallo. 10 + 10 + 5 (racha 1) = 25, más logro Primer chequeo (+20) | 45 |
| 2 | Fallo resuelto. 10 + 10 + 5 (resuelto) + 10 (racha 2) = 35 | 80 |
| 3 | 10 + 10 + 15 (racha 3) = 35, más logro Constante (+50) | 165 → nivel 2 |

Este ejemplo está comprobado en `tests/test_gamificacion.py`.

## Limitaciones (para la memoria)

- **Datos autodeclarados:** nadie puede comprobar que el usuario midió de verdad. Se mitiga con el tope diario,
  el tope de problemas resueltos y no premiando el "ok", pero no se puede evitar del todo.
- **Valores provisionales:** las cifras son una elección razonable, no un resultado experimental.
- **Borrar un vehículo borra sus inspecciones** (ON DELETE CASCADE) y, como los puntos se deducen de ellas,
  también sus puntos y los meses de racha que solo ese vehículo aportaba. Es una consecuencia de no guardar totales.
- **Zona horaria:** las fechas las pone el servidor MySQL (UTC por defecto en Docker). Una inspección hecha
  entre las 00:00 y las 02:00 hora de España puede contarse en el día o mes anterior. Mejora posible: fijar la zona horaria.
- **Sin evaluación con usuarios reales:** no sabemos si estos valores motivan; habría que medirlo (F9 insiste
  en que el efecto depende del contexto).
