# Database backups and recovery

The production Docker Compose configuration includes an automated PostgreSQL backup service.

## Automatic backups

The `backup` service:

- Creates a backup immediately after starting.
- Uses PostgreSQL custom format (`pg_dump -Fc`).
- Stores backups in the persistent `backup_data` Docker volume.
- Runs periodically according to `BACKUP_INTERVAL_SECONDS`.
- Deletes old backups according to `BACKUP_RETENTION_DAYS`.

Default configuration:

```env
BACKUP_INTERVAL_SECONDS=86400
BACKUP_RETENTION_DAYS=7
```

Backups are stored inside the container at `/backups`.

## List available backups

```bash
docker compose -p helpdesk-debian13 --env-file .env.prod -f docker-compose.prod.yml exec backup ls -lh /backups
```

Change the Compose project name if necessary.

## Copy a backup to the host

```bash
docker compose -p helpdesk-debian13 --env-file .env.prod -f docker-compose.prod.yml cp backup:/backups/helpdesk_YYYYMMDDTHHMMSSZ.dump ./helpdesk_backup.dump
```

Replace the example filename with the actual backup filename.

Keep an additional copy outside the Docker host. The Docker volume alone does not protect against disk failure or loss of the host.

## Validate a backup

```bash
docker compose -p helpdesk-debian13 --env-file .env.prod -f docker-compose.prod.yml exec backup pg_restore --list /backups/helpdesk_YYYYMMDDTHHMMSSZ.dump
```

A successful listing indicates that PostgreSQL can read the backup archive.

## Restore a backup

The repository includes `scripts/restore-postgres-backup.sh`.

Run it from the project root on Debian/Linux:

```bash
chmod +x scripts/restore-postgres-backup.sh
COMPOSE_PROJECT=helpdesk-debian13 ./scripts/restore-postgres-backup.sh ./helpdesk_backup.dump
```

The script requires typing `RESTORE` before proceeding.

**Warning:** restoring replaces the current database. Stop application services, verify the backup file, and ensure that you are using the intended Compose project before confirming.

## Important limitations

- Backups are stored in a Docker volume on the same host.
- A host or disk failure can destroy both the database and its backups.
- For production use, copy backups regularly to an independent storage location.
- Periodically test restoration procedures.
