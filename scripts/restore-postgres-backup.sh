#!/bin/sh
set -eu

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 /path/to/helpdesk_backup.dump" >&2
    exit 1
fi

BACKUP_FILE=$1
COMPOSE_PROJECT=${COMPOSE_PROJECT:-helpdesk-debian13}

if [ ! -f "$BACKUP_FILE" ]; then
    echo "Backup file not found: $BACKUP_FILE" >&2
    exit 1
fi

printf '\nWARNING: This will replace the current HelpDesk database.\n'
printf 'Backup to restore: %s\n' "$BACKUP_FILE"
printf 'Type RESTORE to continue: '
read -r confirmation

if [ "$confirmation" != "RESTORE" ]; then
    echo "Restore cancelled."
    exit 1
fi

compose() {
    docker compose -p "$COMPOSE_PROJECT" \
        --env-file .env.prod \
        -f docker-compose.prod.yml "$@"
}

echo "Stopping application services..."
compose stop api worker beat backup

echo "Recreating database..."
compose exec -T db dropdb --maintenance-db=postgres --if-exists -U helpdesk_user helpdesk
compose exec -T db createdb --maintenance-db=postgres -U helpdesk_user -O helpdesk_user helpdesk

echo "Restoring backup..."
cat "$BACKUP_FILE" | compose exec -T db pg_restore \
    -U helpdesk_user \
    -d helpdesk \
    --no-owner \
    --exit-on-error

echo "Starting application services..."
compose start backup api worker beat

echo "Restore completed successfully."
