-- Para que las tildes se guarden bien al cargarse desde Docker
SET NAMES utf8mb4;

-- =====================================================================
-- SafeTrip - Esquema de base de datos (MySQL 8)
-- PFC CFGS DAW - UAX - David Bravo Bravo
-- Se ejecuta primero (01_), después 02_seed.sql
-- =====================================================================

CREATE DATABASE IF NOT EXISTS safetrip
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE safetrip;

-- ---------------------------------------------------------------------
-- 1. USUARIOS
-- La contraseña NUNCA se guarda en claro: se guarda el hash (bcrypt)
-- que genera el backend.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS usuarios (
  id             INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nombre         VARCHAR(80)  NOT NULL,
  email          VARCHAR(120) NOT NULL,
  password_hash  VARCHAR(255) NOT NULL,
  fecha_registro DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_usuarios_email (email)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 2. VEHICULOS (el "garaje" de cada usuario)
-- Solo gasolina y diésel porque son los combustibles para los que
-- tenemos factor de emisión (ver parametros_calculo).
-- fecha_matriculacion sirve para calcular cuándo toca la ITV.
-- presion_*_bar: la que recomienda el fabricante (etiqueta del coche).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS vehiculos (
  id                    INT UNSIGNED NOT NULL AUTO_INCREMENT,
  usuario_id            INT UNSIGNED NOT NULL,
  alias                 VARCHAR(50)  NOT NULL,
  tipo                  ENUM('coche','moto') NOT NULL,
  marca                 VARCHAR(50)  NOT NULL,
  modelo                VARCHAR(50)  NOT NULL,
  matricula             VARCHAR(10)  NULL,
  fecha_matriculacion   DATE         NOT NULL,
  combustible           ENUM('gasolina','diesel') NOT NULL,
  consumo_medio_l100    DECIMAL(4,1) NULL,
  km_anuales            INT UNSIGNED NULL,
  km_actuales           INT UNSIGNED NOT NULL DEFAULT 0,
  presion_delantera_bar DECIMAL(3,2) NULL,
  presion_trasera_bar   DECIMAL(3,2) NULL,
  PRIMARY KEY (id),
  CONSTRAINT fk_vehiculos_usuario
    FOREIGN KEY (usuario_id) REFERENCES usuarios (id)
    ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 3. PUNTOS_INSPECCION (catálogo de lo que pregunta el wizard)
-- El wizard se construye leyendo esta tabla, así añadir o quitar
-- comprobaciones no obliga a tocar el código.
--  - tipo_respuesta 'estado'  -> el usuario elige ok / atención / fallo
--  - tipo_respuesta 'presion' -> el usuario mete la presión en bar
--  - eje: para saber con qué presión recomendada comparar
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS puntos_inspeccion (
  id             INT UNSIGNED NOT NULL AUTO_INCREMENT,
  categoria      ENUM('neumaticos','liquidos','frenos','luces','arrastre','seguridad') NOT NULL,
  nombre         VARCHAR(100) NOT NULL,
  descripcion    VARCHAR(255) NULL,
  aplica_a       ENUM('coche','moto','ambos') NOT NULL DEFAULT 'ambos',
  tipo_respuesta ENUM('estado','presion') NOT NULL DEFAULT 'estado',
  eje            ENUM('delantero','trasero') NULL,
  orden          TINYINT UNSIGNED NOT NULL,
  PRIMARY KEY (id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 4. INSPECCIONES (cada vez que el usuario hace el chequeo pre-viaje)
-- El resultado global NO se guarda: se deduce de los resultados
-- de abajo (así no hay datos duplicados).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS inspecciones (
  id             INT UNSIGNED NOT NULL AUTO_INCREMENT,
  vehiculo_id    INT UNSIGNED NOT NULL,
  fecha          DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  km             INT UNSIGNED NOT NULL,
  puntos_ganados INT UNSIGNED NOT NULL DEFAULT 0,
  notas          VARCHAR(255) NULL,
  PRIMARY KEY (id),
  KEY idx_inspecciones_vehiculo_fecha (vehiculo_id, fecha),
  CONSTRAINT fk_inspecciones_vehiculo
    FOREIGN KEY (vehiculo_id) REFERENCES vehiculos (id)
    ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 5. RESULTADOS_INSPECCION (una fila por cada punto del wizard)
-- presion_bar solo se rellena en los puntos de tipo 'presion'.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS resultados_inspeccion (
  id            INT UNSIGNED NOT NULL AUTO_INCREMENT,
  inspeccion_id INT UNSIGNED NOT NULL,
  punto_id      INT UNSIGNED NOT NULL,
  estado        ENUM('ok','atencion','fallo') NOT NULL,
  presion_bar   DECIMAL(3,2) NULL,
  nota          VARCHAR(255) NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_resultado_inspeccion_punto (inspeccion_id, punto_id),
  CONSTRAINT fk_resultados_inspeccion
    FOREIGN KEY (inspeccion_id) REFERENCES inspecciones (id)
    ON DELETE CASCADE,
  CONSTRAINT fk_resultados_punto
    FOREIGN KEY (punto_id) REFERENCES puntos_inspeccion (id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 6. TIPOS_MANTENIMIENTO (catálogo: ITV, aceite, filtros, pastillas...)
-- intervalo_km / intervalo_meses: cada cuánto toca. Pueden ser NULL
-- (la ITV se calcula por antigüedad en el código, y otros intervalos
-- están pendientes de validar).
-- fuente: de dónde sale el dato. Obligatorio, nada se inventa.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tipos_mantenimiento (
  id              INT UNSIGNED NOT NULL AUTO_INCREMENT,
  codigo          VARCHAR(30)  NOT NULL,
  nombre          VARCHAR(80)  NOT NULL,
  aplica_a        ENUM('coche','moto','ambos') NOT NULL DEFAULT 'ambos',
  intervalo_km    INT UNSIGNED NULL,
  intervalo_meses SMALLINT UNSIGNED NULL,
  fuente          VARCHAR(255) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_tipos_mantenimiento_codigo (codigo)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 7. MANTENIMIENTOS (lo que el usuario ya ha hecho a su vehículo)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS mantenimientos (
  id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  vehiculo_id INT UNSIGNED NOT NULL,
  tipo_id     INT UNSIGNED NOT NULL,
  fecha       DATE         NOT NULL,
  km          INT UNSIGNED NOT NULL,
  coste       DECIMAL(8,2) NULL,
  notas       VARCHAR(255) NULL,
  PRIMARY KEY (id),
  KEY idx_mantenimientos_vehiculo_tipo (vehiculo_id, tipo_id, fecha),
  CONSTRAINT fk_mantenimientos_vehiculo
    FOREIGN KEY (vehiculo_id) REFERENCES vehiculos (id)
    ON DELETE CASCADE,
  CONSTRAINT fk_mantenimientos_tipo
    FOREIGN KEY (tipo_id) REFERENCES tipos_mantenimiento (id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 7b. INTERVALOS_VEHICULO (cada cuánto toca, según el manual de ESE vehículo)
-- Tiene prioridad sobre el intervalo genérico de tipos_mantenimiento.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS intervalos_vehiculo (
  vehiculo_id     INT UNSIGNED NOT NULL,
  tipo_id         INT UNSIGNED NOT NULL,
  intervalo_km    INT UNSIGNED NULL,
  intervalo_meses SMALLINT UNSIGNED NULL,
  PRIMARY KEY (vehiculo_id, tipo_id),
  CONSTRAINT fk_intervalos_vehiculo
    FOREIGN KEY (vehiculo_id) REFERENCES vehiculos (id)
    ON DELETE CASCADE,
  CONSTRAINT fk_intervalos_tipo
    FOREIGN KEY (tipo_id) REFERENCES tipos_mantenimiento (id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 8. PARAMETROS_CALCULO
-- Todas las constantes del cálculo de consumo/CO2 viven aquí, cada una
-- con su fuente. El código Python las lee de esta tabla, no las lleva
-- "escritas a mano".
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS parametros_calculo (
  clave       VARCHAR(50)   NOT NULL,
  valor       DECIMAL(10,4) NOT NULL,
  unidad      VARCHAR(30)   NULL,
  descripcion VARCHAR(255)  NULL,
  fuente      VARCHAR(255)  NOT NULL,
  PRIMARY KEY (clave)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 9. LOGROS (catálogo de la gamificación)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS logros (
  id           INT UNSIGNED NOT NULL AUTO_INCREMENT,
  codigo       VARCHAR(30)  NOT NULL,
  nombre       VARCHAR(60)  NOT NULL,
  descripcion  VARCHAR(255) NOT NULL,
  puntos_bonus INT UNSIGNED NOT NULL DEFAULT 0,
  PRIMARY KEY (id),
  UNIQUE KEY uq_logros_codigo (codigo)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 10. USUARIOS_LOGROS (relación N:M entre usuarios y logros)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS usuarios_logros (
  usuario_id      INT UNSIGNED NOT NULL,
  logro_id        INT UNSIGNED NOT NULL,
  fecha_obtenido  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (usuario_id, logro_id),
  CONSTRAINT fk_ul_usuario
    FOREIGN KEY (usuario_id) REFERENCES usuarios (id)
    ON DELETE CASCADE,
  CONSTRAINT fk_ul_logro
    FOREIGN KEY (logro_id) REFERENCES logros (id)
) ENGINE=InnoDB;
