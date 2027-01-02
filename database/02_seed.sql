-- Para que las tildes se guarden bien al cargarse desde Docker
SET NAMES utf8mb4;

-- =====================================================================
-- SafeTrip - Datos iniciales (catálogos)
-- Ejecutar DESPUÉS de 01_schema.sql
-- Las fuentes completas están en docs/fuentes.md
-- =====================================================================

USE safetrip;

-- ---------------------------------------------------------------------
-- PUNTOS DEL WIZARD DE INSPECCIÓN
-- (categoria, nombre, descripcion, aplica_a, tipo_respuesta, eje, orden)
-- Ojo: el contenido de esta lista hay que validarlo con el mecánico.
-- ---------------------------------------------------------------------
INSERT INTO puntos_inspeccion
  (categoria, nombre, descripcion, aplica_a, tipo_respuesta, eje, orden)
VALUES
  -- Neumáticos
  ('neumaticos', 'Presión neumático delantero izquierdo', 'Mídela en frío, antes de circular.', 'coche', 'presion', 'delantero', 1),
  ('neumaticos', 'Presión neumático delantero derecho',   'Mídela en frío, antes de circular.', 'coche', 'presion', 'delantero', 2),
  ('neumaticos', 'Presión neumático trasero izquierdo',   'Mídela en frío, antes de circular.', 'coche', 'presion', 'trasero',   3),
  ('neumaticos', 'Presión neumático trasero derecho',     'Mídela en frío, antes de circular.', 'coche', 'presion', 'trasero',   4),
  ('neumaticos', 'Presión rueda delantera', 'Mídela en frío, antes de circular.', 'moto', 'presion', 'delantero', 5),
  ('neumaticos', 'Presión rueda trasera',   'Mídela en frío, antes de circular.', 'moto', 'presion', 'trasero',   6),
  ('neumaticos', 'Estado del dibujo y laterales', 'Revisa desgaste, grietas, bultos o cuerpos extraños.', 'ambos', 'estado', NULL, 7),

  -- Líquidos
  ('liquidos', 'Nivel de aceite del motor', 'Con el motor frío y el vehículo en llano.', 'ambos', 'estado', NULL, 8),
  ('liquidos', 'Nivel de refrigerante', 'Solo si tu vehículo es de refrigeración líquida.', 'ambos', 'estado', NULL, 9),
  ('liquidos', 'Líquido limpiaparabrisas', 'Comprueba que el depósito tiene líquido.', 'coche', 'estado', NULL, 10),

  -- Frenos
  ('frenos', 'Nivel del líquido de frenos', 'Debe estar entre las marcas de mínimo y máximo.', 'ambos', 'estado', NULL, 11),
  ('frenos', 'Tacto del freno', 'Pedal o maneta firmes, sin que se hundan ni se noten esponjosos.', 'ambos', 'estado', NULL, 12),
  ('frenos', 'Ruidos o vibraciones al frenar', 'Chirridos, roces o vibraciones al frenar suave.', 'ambos', 'estado', NULL, 13),

  -- Iluminación
  ('luces', 'Luces de cruce y carretera', NULL, 'ambos', 'estado', NULL, 14),
  ('luces', 'Luces de freno', NULL, 'ambos', 'estado', NULL, 15),
  ('luces', 'Intermitentes', NULL, 'ambos', 'estado', NULL, 16),
  ('luces', 'Luz de marcha atrás', NULL, 'coche', 'estado', NULL, 17),

  -- Kit de arrastre (moto) y seguridad
  ('arrastre', 'Tensión de la cadena', NULL, 'moto', 'estado', NULL, 18),
  ('arrastre', 'Limpieza y engrase de la cadena', NULL, 'moto', 'estado', NULL, 19),
  ('arrastre', 'Desgaste de piñón y corona', NULL, 'moto', 'estado', NULL, 20),
  ('seguridad', 'Triángulos de emergencia', NULL, 'coche', 'estado', NULL, 21),
  ('seguridad', 'Chaleco reflectante', NULL, 'ambos', 'estado', NULL, 22),
  ('seguridad', 'Rueda de repuesto o kit antipinchazos', NULL, 'coche', 'estado', NULL, 23);

-- ---------------------------------------------------------------------
-- TIPOS DE MANTENIMIENTO
-- Los intervalos en NULL son PENDIENTES: se rellenarán con el manual
-- del fabricante y la entrevista al mecánico. No se inventan.
-- ---------------------------------------------------------------------
INSERT INTO tipos_mantenimiento
  (codigo, nombre, aplica_a, intervalo_km, intervalo_meses, fuente)
VALUES
  ('ITV', 'ITV (Inspección Técnica de Vehículos)', 'ambos', NULL, NULL,
   'Real Decreto 920/2017. El plazo depende del tipo de vehículo y su antigüedad, se calcula en el código. Ver docs/fuentes.md (F6).'),
  ('ACEITE', 'Cambio de aceite y filtro de aceite', 'ambos', NULL, NULL,
   'PENDIENTE: manual del fabricante + entrevista a mecánico.'),
  ('FILTRO_AIRE', 'Filtro de aire', 'ambos', NULL, NULL,
   'PENDIENTE: manual del fabricante + entrevista a mecánico. Nota: en motores de inyección no mejora el consumo, solo el rendimiento (ver docs/fuentes.md, F3).'),
  ('KIT_ARRASTRE', 'Kit de arrastre (cadena, piñón y corona)', 'moto', NULL, NULL,
   'PENDIENTE: manual del fabricante + entrevista a mecánico.'),
  ('PASTILLAS', 'Pastillas de freno', 'ambos', NULL, NULL,
   'PENDIENTE: manual del fabricante + entrevista a mecánico.');

-- ---------------------------------------------------------------------
-- PARAMETROS DE CÁLCULO (cada uno con su fuente)
-- ---------------------------------------------------------------------
INSERT INTO parametros_calculo
  (clave, valor, unidad, descripcion, fuente)
VALUES
  ('extra_consumo_pct_por_psi', 0.2000, '% por psi',
   'Aumento de consumo por cada psi que la presión media de las ruedas está por debajo de la recomendada.',
   'fueleconomy.gov (DOE/EPA). Dato de EE.UU., limitación a explicar en la memoria. Ver docs/fuentes.md (F1).'),
  ('psi_por_bar', 14.5038, 'psi/bar',
   'Conversión de unidades: el usuario mide en bar y el dato de la fuente está en psi.',
   'Conversión de unidades estándar (1 bar = 14,5038 psi).'),
  ('co2_kg_litro_gasolina', 2.3700, 'kg CO2/litro',
   'CO2 emitido al quemar un litro de gasolina (sin bioetanol).',
   'Calculado: 0,00003167 TJ/l x 74,83 tCO2/TJ. Tabla de factores del MITECO. PENDIENTE contrastar con el Registro de huella de carbono. Ver docs/fuentes.md (F5).'),
  ('co2_kg_litro_diesel', 2.6820, 'kg CO2/litro',
   'CO2 emitido al quemar un litro de gasóleo A.',
   'Calculado: 0,0000364 TJ/l x 73,68 tCO2/TJ. Tabla de factores del MITECO. PENDIENTE contrastar con el Registro de huella de carbono. Ver docs/fuentes.md (F5).'),

  -- Tolerancias del wizard: PROVISIONALES (decisión de diseño, sin fuente todavía)
  ('presion_tolerancia_ok_bar', 0.2000, 'bar',
   'Diferencia máxima con la presión recomendada para dar la rueda por correcta.',
   'PROVISIONAL: valor de diseño sin fuente. Validar con la entrevista al mecánico. Ver docs/fuentes.md.'),
  ('presion_tolerancia_fallo_bar', 0.5000, 'bar',
   'A partir de esta diferencia la rueda se marca como fallo (entre las dos tolerancias, atención).',
   'PROVISIONAL: valor de diseño sin fuente. Validar con la entrevista al mecánico. Ver docs/fuentes.md.');

-- ---------------------------------------------------------------------
-- LOGROS (gamificación)
-- Los puntos bonus son decisiones de diseño del juego, no datos
-- científicos. Se documentarán como tal en la memoria.
-- ---------------------------------------------------------------------
INSERT INTO logros (codigo, nombre, descripcion, puntos_bonus)
VALUES
  ('PRIMER_CHEQUEO',   'Primer chequeo',   'Has completado tu primera inspección pre-viaje.', 20),
  ('RACHA_3_MESES',    'Constante',        'Has hecho al menos un chequeo al mes durante 3 meses seguidos.', 50),
  ('PRESION_PERFECTA', 'Presión perfecta', 'Todas las ruedas estaban en la presión recomendada.', 15),
  ('GARAJE_DOBLE',     'Garaje doble',     'Tienes dos o más vehículos en tu garaje.', 10);
