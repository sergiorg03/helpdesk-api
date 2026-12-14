# Debian 13 Deployment Guide

This guide describes how to deploy HelpDesk API on Debian 13 (Trixie) using Docker Engine and Docker Compose.

The deployment uses the production Compose configuration and the published container image from GitHub Container Registry (GHCR).

## 1. Requirements

- Debian 13 (64-bit).
- Git.
- Docker Engine.
- Docker Compose plugin.
- Internet connection.
- At least 2 GB of RAM recommended.
- Sufficient disk space for Docker images and persistent database volumes.

Verify Docker and Compose:

```bash
git --version
docker --version
docker compose version
```

If Docker is not installed, follow the official [Docker Engine installation guide for Debian](https://docs.docker.com/engine/install/debian/).

Allow your user to run Docker without `sudo`:

```bash
sudo usermod -aG docker "$USER"
```

Log out and back in for the group membership to take effect.

## 2. Clone the repository

Clone the project and enter its directory:

```bash
git clone https://github.com/sergiorg03/helpdesk-api.git
cd helpdesk-api
```

## 3. Configure environment variables

Create the production environment file:

```bash
cp .env.example .env.prod
chmod 600 .env.prod
nano .env.prod
```

Configure the following values:

| Variable                  | Description                                        |
| ------------------------- | -------------------------------------------------- |
| `POSTGRES_PASSWORD`       | Strong, unique PostgreSQL password. Required.      |
| `SECRET_KEY`              | Random secret of at least 32 characters. Required. |
| `API_PORT`                | Host-side API port. For example, `8001`.           |
| `SMTP_HOST`               | SMTP server hostname. Optional.                    |
| `SMTP_PORT`               | SMTP server port.                                  |
| `SMTP_USER`               | SMTP username.                                     |
| `SMTP_PASSWORD`           | SMTP password.                                     |
| `SMTP_FROM_EMAIL`         | Sender email address.                              |
| `SMTP_USE_TLS`            | Enable SMTP TLS when required.                     |
| `SMTP_USE_SSL`            | Enable SMTP SSL when required.                     |
| `PASSWORD_RESET_BASE_URL` | Public frontend URL used for password reset links. |

Generate secure values with OpenSSL:

```bash
openssl rand -hex 32
```

Generate separate values for `POSTGRES_PASSWORD` and `SECRET_KEY`.

For a local test deployment, `API_PORT=8001` is a convenient choice.

The Compose configuration supplies the internal PostgreSQL and Redis URLs to the application containers. PostgreSQL and Redis do not need to be exposed on host ports.

Email functionality requires valid SMTP configuration. Password-reset links also require an appropriate `PASSWORD_RESET_BASE_URL`.

**Security:**

- Never commit `.env.prod` to Git.
- Never publish passwords, JWT secrets or SMTP credentials.
- Keep file permissions restricted.
- Use unique secrets for each deployment.

## 4. Validate the Compose configuration

Run:

```bash
docker compose -p helpdesk-debian13 --env-file .env.prod -f docker-compose.prod.yml config --quiet
```

If the command completes without errors, the configuration is valid.

## 5. Download container images

Pull the images:

```bash
docker compose -p helpdesk-debian13 --env-file .env.prod -f docker-compose.prod.yml pull
```

The deployment uses:

- HelpDesk API from GHCR.
- PostgreSQL 17.
- Redis 7.

## 6. Start the deployment

Start all services:

```bash
docker compose -p helpdesk-debian13 --env-file .env.prod -f docker-compose.prod.yml up -d
```

Docker Compose starts the database and Redis, waits for their health checks, executes Alembic migrations and then starts the API and Celery services.

The deployment contains:

| Service   | Purpose                        |
| --------- | ------------------------------ |
| `db`      | PostgreSQL database            |
| `redis`   | Redis broker and cache         |
| `migrate` | Alembic database migrations    |
| `api`     | FastAPI application            |
| `worker`  | Celery background worker       |
| `beat`    | Celery periodic task scheduler |

## 7. Verify the deployment

List containers:

```bash
docker compose -p helpdesk-debian13 --env-file .env.prod -f docker-compose.prod.yml ps
```

Check the API health endpoint:

```bash
curl http://127.0.0.1:8001/health
```

Check the interactive API documentation:

```bash
curl -I http://127.0.0.1:8001/docs
```

Swagger UI is available at:

`http://127.0.0.1:8001/docs`

The API port is bound to the Debian machine's loopback interface. In a VirtualBox NAT setup, perform these checks inside Debian. External access requires additional network configuration.

## 8. Logs and troubleshooting

View logs for all services:

```bash
docker compose -p helpdesk-debian13 --env-file .env.prod -f docker-compose.prod.yml logs
```

Follow API logs:

```bash
docker compose -p helpdesk-debian13 --env-file .env.prod -f docker-compose.prod.yml logs -f api
```

Follow worker logs:

```bash
docker compose -p helpdesk-debian13 --env-file .env.prod -f docker-compose.prod.yml logs -f worker
```

Follow Beat logs:

```bash
docker compose -p helpdesk-debian13 --env-file .env.prod -f docker-compose.prod.yml logs -f beat
```

Check the migration service:

```bash
docker compose -p helpdesk-debian13 --env-file .env.prod -f docker-compose.prod.yml logs migrate
```

If the API is unhealthy, check its logs and confirm that PostgreSQL, Redis and migrations completed successfully.

## 9. Restart and stop services

Restart the deployment:

```bash
docker compose -p helpdesk-debian13 --env-file .env.prod -f docker-compose.prod.yml restart
```

Stop and remove containers and the Compose network:

```bash
docker compose -p helpdesk-debian13 --env-file .env.prod -f docker-compose.prod.yml down
```

Named volumes are retained by this command.

**Warning:** Do not use `down -v` unless you deliberately intend to delete persistent database and service data.

## 10. Update the application

Download the latest published images:

```bash
docker compose -p helpdesk-debian13 --env-file .env.prod -f docker-compose.prod.yml pull
```

Recreate services with the updated images:

```bash
docker compose -p helpdesk-debian13 --env-file .env.prod -f docker-compose.prod.yml up -d
```

The migration service applies any pending Alembic migrations before the application services start.

Check the deployment again:

```bash
docker compose -p helpdesk-debian13 --env-file .env.prod -f docker-compose.prod.yml ps
```

```bash
curl http://127.0.0.1:8001/health
```

## 11. Persistent data

Docker Compose uses named volumes to retain data:

- `helpdesk-debian13_postgres_data`
- `helpdesk-debian13_redis_data`
- `helpdesk-debian13_celerybeat_data`

These volumes are retained when containers are stopped or recreated.

Back up the database regularly before performing maintenance or upgrades.

## 12. Security considerations

- Keep PostgreSQL and Redis inaccessible from public interfaces.
- Do not expose the Docker daemon over an unsecured network.
- Use strong, unique secrets.
- Keep Debian and Docker updated.
- Configure SMTP credentials securely.
- Use HTTPS through a properly configured reverse proxy when exposing the API publicly.
- Maintain regular database backups.
- Do not use this local VirtualBox test environment as a publicly accessible production server.

---

**Deployment target:** Debian 13 (Trixie)
**Container orchestration:** Docker Compose
**Application image:** `ghcr.io/sergiorg03/helpdesk-api:latest`
**Database:** PostgreSQL 17
**Cache and task broker:** Redis 7
**API framework:** FastAPI
**Background processing:** Celery
