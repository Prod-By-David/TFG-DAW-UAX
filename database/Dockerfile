# MySQL con el esquema y los datos iniciales dentro de la imagen.
# Los scripts solo se ejecutan la primera vez, cuando el disco de datos está vacío.
FROM mysql:8.4
COPY 01_schema.sql 02_seed.sql /docker-entrypoint-initdb.d/
# performance-schema desactivado y buffer pequeño: para que quepa en 512 MB de RAM
CMD ["mysqld", "--character-set-server=utf8mb4", "--collation-server=utf8mb4_unicode_ci", "--performance-schema=OFF", "--innodb-buffer-pool-size=128M"]
