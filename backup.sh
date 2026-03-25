#!/bin/sh
# Горячий бэкап SQLite с ротацией
# Cron: 0 2 * * * /path/to/backup.sh

set -eu

DB_PATH="${DB_PATH:-data/notes.db}"
BACKUP_DIR="${BACKUP_DIR:-backups}"
RETENTION_DAYS="${RETENTION_DAYS:-7}"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"
}

# Проверка зависимостей
if ! command -v sqlite3 >/dev/null 2>&1; then
    log "ОШИБКА: sqlite3 не найден"
    exit 1
fi

if ! command -v gzip >/dev/null 2>&1; then
    log "ОШИБКА: gzip не найден"
    exit 1
fi

# Проверка что БД существует
if [ ! -f "$DB_PATH" ]; then
    log "ОШИБКА: файл БД не найден: $DB_PATH"
    exit 1
fi

mkdir -p "$BACKUP_DIR"

TIMESTAMP=$(date '+%Y-%m-%d_%H-%M-%S')
BACKUP_FILE="${BACKUP_DIR}/notes_${TIMESTAMP}.db"
BACKUP_GZ="${BACKUP_FILE}.gz"

log "Начало бэкапа: $DB_PATH -> $BACKUP_GZ"

# Горячий бэкап через sqlite3 .backup (безопасно для WAL)
if ! sqlite3 "$DB_PATH" ".backup '${BACKUP_FILE}'"; then
    log "ОШИБКА: sqlite3 .backup завершился с ошибкой"
    rm -f "$BACKUP_FILE"
    exit 1
fi

# Сжатие
if ! gzip "$BACKUP_FILE"; then
    log "ОШИБКА: gzip завершился с ошибкой"
    rm -f "$BACKUP_FILE"
    exit 1
fi

BACKUP_SIZE=$(du -h "$BACKUP_GZ" | cut -f1)
log "Бэкап создан: $BACKUP_GZ ($BACKUP_SIZE)"

# Ротация старых бэкапов
find "$BACKUP_DIR" -name "notes_*.db.gz" -type f -mtime +"$RETENTION_DAYS" 2>/dev/null | while IFS= read -r old_backup; do
    rm -f "$old_backup"
    log "Удален старый бэкап: $old_backup"
done

log "Бэкап завершен успешно"
