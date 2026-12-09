#!/bin/sh
# scripts/backup.sh
# Backup diario: pg_dump + cifrado GPG + retención 7 días
# RNF-16: respaldo diario pg_dump + restauración mensual probada

set -e

BACKUP_DIR="${BACKUP_DIR:-/backup}"
DATE=$(date +%Y%m%d_%H%M%S)
DUMP_FILE="${BACKUP_DIR}/inclulab_${DATE}.dump"
ENC_FILE="${DUMP_FILE}.gpg"

# Verificar que el directorio de backup existe
mkdir -p "${BACKUP_DIR}"

# Verificar que la contraseña GPG está disponible
if [ ! -f "${GPG_PASSPHRASE_FILE}" ]; then
    echo "ERROR: GPG_PASSPHRASE_FILE no encontrado: ${GPG_PASSPHRASE_FILE}" >&2
    exit 1
fi

# Ejecutar pg_dump
echo "Iniciando pg_dump a las $(date -Iseconds)..."
pg_dump -Fc -Z9 -h postgres -U inclulab -d inclulab -f "${DUMP_FILE}"

if [ ! -f "${DUMP_FILE}" ]; then
    echo "ERROR: pg_dump no generó archivo de salida" >&2
    exit 1
fi

DUMP_SIZE=$(stat -c%s "${DUMP_FILE}")
echo "pg_dump completado: ${DUMP_FILE} (${DUMP_SIZE} bytes)"

# Cifrar con GPG simétrico
echo "Cifrando con GPG..."
gpg --symmetric --batch --yes --passphrase-file "${GPG_PASSPHRASE_FILE}" \
    --output "${ENC_FILE}" "${DUMP_FILE}"

if [ ! -f "${ENC_FILE}" ]; then
    echo "ERROR: GPG no generó archivo cifrado" >&2
    exit 1
fi

# Eliminar dump sin cifrar
rm -f "${DUMP_FILE}"

ENC_SIZE=$(stat -c%s "${ENC_FILE}")
echo "Cifrado completado: ${ENC_FILE} (${ENC_SIZE} bytes)"

# Retención: eliminar archivos .gpg con más de 7 días
echo "Aplicando retención (7 días)..."
find "${BACKUP_DIR}" -name "*.gpg" -mtime +7 -delete

# Log
echo "Backup completado: ${ENC_FILE} $(date -Iseconds)" >> "${BACKUP_DIR}/backup.log"

exit 0