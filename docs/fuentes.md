# Registro de fuentes – SafeTrip

Aquí se anota de dónde sale cada dato o regla que usa la aplicación.
Fecha de consulta de todas las fuentes: **20/11/2026**.

Cada fuente tiene un código (F1, F2...) que se cita desde la base de datos
(`parametros_calculo`, `tipos_mantenimiento`) y desde la memoria.

---

## F1 – Neumáticos: aumento de consumo por presión baja

- **Dato:** el consumo empeora un 0,2 % por cada psi que baja la presión media de las cuatro ruedas.
- **Se usa en:** cálculo de consumo extra (`extra_consumo_pct_por_psi`).
- **Fuente:** fueleconomy.gov (Departamento de Energía y EPA de EE. UU.), sección de mantenimiento.
  https://www.fueleconomy.gov/feg/maintain.jsp
- **Limitación:** datos de EE. UU. aplicados a España. Hay que explicarlo en la memoria.
  El mismo sitio indica que mantener la presión correcta mejora el consumo un 0,6 % de media
  (hasta un 3 % en algunos casos).

## F2 – Neumáticos: efecto de presiones muy bajas

- **Dato:** con las ruedas al 75 % de la presión recomendada el consumo sube un 2-3 %;
  al 50 %, entre un 5 y un 10 %.
- **Se usa en:** para contrastar que el resultado de F1 tiene sentido (orden de magnitud).
- **Fuente:** Oak Ridge National Laboratory, publicado en "Fact #983" del Departamento de Energía.
  https://www.energy.gov/eere/vehicles/articles/fact-983-june-26-2017-proper-tire-pressure-saves-fuel
- **Recomendación de uso:** revisar la presión una vez al mes. Se usa de base para la
  **racha mensual** de la gamificación.

## F3 – Filtro de aire: mito desmentido

- **Dato:** en coches modernos de inyección (desde principios de los 80) y en diésel,
  cambiar un filtro de aire obstruido **no mejora el consumo**; mejora la aceleración.
  Solo en coches con carburador hay mejora de consumo.
- **Se usa en:** el filtro de aire es un aviso de mantenimiento/rendimiento, **no entra** en el cálculo de CO₂.
- **Fuentes:**
  - Fact #568 (DOE / Oak Ridge National Laboratory):
    https://www.energy.gov/cmei/vehicles/fact-568-april-27-2009-modern-cars-replacing-air-filter-will-improve-performance-not
  - Estudio "Effect of Intake Air Filter Condition on Vehicle Fuel Economy" (OSTI):
    https://www.osti.gov/biblio/948545
- **Nota:** corrige lo que ponía la propuesta inicial (cambio de filtros como reducción de huella).

## F4 – Conducción agresiva

- **Dato:** la conducción agresiva (velocidad, acelerones y frenazos) empeora el consumo aproximadamente
  un 15-30 % en autopista y un 10-40 % en tráfico de paradas y arranques.
- **Se usa en:** base para las recomendaciones de conducción eficiente.
- **Fuente:** fueleconomy.gov – Gas Mileage Tips. https://www.fueleconomy.gov/FEG/factors.shtml

## F5 – Factores de emisión de CO₂ por litro de combustible

- **Método:** emisiones = dato de actividad × factor de emisión.
  Aquí: litros de combustible × kg de CO₂ por litro.
  https://www.miteco.gob.es/content/dam/miteco/es/cambio-climatico/temas/mitigacion-politicas-y-medidas/viajespormotivosdetrabajo_tcm30-486205.pdf
- **Datos de partida (tabla de factores del MITECO):**
  https://www.miteco.gob.es/content/dam/miteco/es/cambio-climatico/temas/comercio-de-derechos-de-emision/rcde-2/260722_FACTORES_C%C3%81LCULO_ETS2.pdf

  | Combustible    | Energía por litro (TJ/l) | Factor (tCO₂/TJ) | kg CO₂/litro (calculado) |
  |----------------|--------------------------|------------------|--------------------------|
  | Gasolina E0    | 0,00003167               | 74,83            | ≈ 2,370                  |
  | Gasóleo A      | 0,0000364                | 73,68            | ≈ 2,682                  |

- **Pendiente:** contrastar estos valores con el documento oficial de factores de emisión del
  Registro de huella de carbono del MITECO.
- **Limitaciones:** gasolina E0 = sin bioetanol (la que se vende en gasolineras puede llevar mezcla);
  solo se cuenta CO₂ de combustión, no CH₄ ni N₂O.

## F6 – Periodicidad de la ITV

- **Norma:** Real Decreto 920/2017, por el que se regula la inspección técnica de vehículos.
  (Pendiente: localizar el enlace del BOE para citarlo.)
- **Regla para turismos:** primera ITV a los 4 años, después cada 2 años, y cada año a partir de los 10 años.
- **Regla para motocicletas y cuatriciclos:** primera ITV a los 4 años y después cada 2. (Pendiente: confirmar en el texto del BOE si hay algún tramo anual para motos antiguas.)
- **Simplificaciones del cálculo:** ver el comentario al inicio de `backend/app/servicios/itv.py`.
- **Ciclomotores** (fuera del alcance de la app): 3 años y después cada 2.
- **Fuente:** Administración General del Estado.
  https://administracion.gob.es/pag_Home/gl/Tu-espacio-europeo/derechos-obligaciones/ciudadanos/vehiculos/itv.html
- **Contraste:** RACE. https://www.race.es/cuando-pasar-itv-matricula

---

## F7 – Entrevista a un mecánico (pendiente de realizar)

- **Se usará para:** validar la lista del wizard, los intervalos de aceite, filtros y pastillas
  y las tolerancias de presión.
- **Guion:** documento "SafeTrip – Guion de entrevista a un mecánico".
- **Cuando se haga:** anotar nombre (si autoriza), taller, fecha y resumen de respuestas.

## F8 – Qué es la gamificación

- **Dato:** la gamificación es el uso de elementos de diseño de juegos en contextos que no son juegos.
- **Se usa en:** definición del módulo de gamificación en la memoria.
- **Fuente:** Deterding, S., Dixon, D., Khaled, R. y Nacke, L. (2011). From game design elements to gamefulness:
  Defining "gamification". Proceedings of the 15th International Academic MindTrek Conference, 9-15.
  https://doi.org/10.1145/2181037.2181040

## F9 – Eficacia de la gamificación y condiciones de uso

- **Dato:** revisión de 24 estudios empíricos. La mayoría encuentra efectos positivos, pero no todos los elementos
  funcionan igual y el resultado depende del contexto y de las características de los usuarios.
  Algunos participantes rechazaban la competición.
- **Se usa en:** justificar que la gamificación de SafeTrip se centre en el progreso personal (sin ranking
  entre usuarios) y en declarar sus limitaciones.
- **Fuente:** Hamari, J., Koivisto, J. y Sarsa, H. (2014). Does gamification work? A literature review of empirical
  studies on gamification. 47th Hawaii International Conference on System Sciences, 3025-3034.
  https://doi.org/10.1109/HICSS.2014.377
- **Actualización más amplia (más de 800 trabajos revisados):** Koivisto, J. y Hamari, J. (2019). The rise of
  motivational information systems: A review of gamification research. International Journal of Information
  Management, 45, 191-210.
- **Nota:** las puntuaciones concretas (puntos por inspección, bonus de logros) son decisiones de diseño propias,
  no salen de estas fuentes. Hay que decirlo así en la memoria.

## Contraste entre F1 y F2 (resultado del modelo)

Con una presión recomendada de 2,2 bar, nuestro modelo lineal (F1) da:

| Presión | Déficit medio | Consumo extra (modelo) | Consumo extra (ORNL, F2) |
|---------|---------------|------------------------|--------------------------|
| 75 % de la recomendada | 8,0 psi  | 1,6 %  | 2-3 %  |
| 50 % de la recomendada | 16,0 psi | 3,2 %  | 5-10 % |

El modelo da menos que el estudio del ORNL, así que es **conservador**: no exagera el impacto.
Hay una prueba automática que lo comprueba (`tests/test_consumo.py`).
Posible explicación a comentar en la memoria: F1 es una media y para presiones muy bajas el efecto no es lineal.

## Pendiente de investigar / validar

1. **Intervalos de aceite, filtros y pastillas:** la app ya permite ponerlos por vehículo (según su manual).
   La entrevista a un mecánico servirá para fijar valores por defecto en `tipos_mantenimiento`.
2. **Contenido del wizard de inspección** (lista de comprobaciones): validar con el mecánico.
3. **Factores de emisión:** contrastar con el Registro de huella de carbono del MITECO.
4. **Motos:** no se ha encontrado fuente para aplicar el cálculo de CO₂ por presión.
   Para motos la app solo hará el chequeo de seguridad y los avisos de ITV/mantenimiento.
5. **Enlace al BOE** del Real Decreto 920/2017.
6. **Tolerancias de presión del wizard** (`presion_tolerancia_ok_bar` = 0,2 y `presion_tolerancia_fallo_bar` = 0,5):
   son valores provisionales de diseño. Validar con el mecánico y citar la fuente.

## Fórmula de consumo y CO₂ (resumen)

```
deficit_psi        = (presion_recomendada_bar - presion_media_medida_bar) * psi_por_bar
extra_consumo_pct  = 0,2 * deficit_psi                      (F1)
litros_extra       = litros_consumidos_periodo * extra_consumo_pct / 100
co2_extra_kg       = litros_extra * kg_co2_por_litro        (F5)
```

Ejemplo: coche de 6 l/100 km que hace 10.000 km/año → 600 litros.
Con 6 psi de déficit: 1,2 % → 7,2 litros extra → unos 17 kg de CO₂ al año (gasolina).
