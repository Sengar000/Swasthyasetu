# SwasthyaSetu local foundation

Run the following commands from `backend/` with Docker Desktop running in
Linux container mode. Use Docker Compose v2 with additional build contexts.
Keep the sibling `ai/` directory in place. Compose builds the Django app
in /app and copies the engine and draft rules to /ai.

## First run

In PowerShell, create a local configuration only if one does not exist.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Set DJANGO_SECRET_KEY and POSTGRES_PASSWORD to separate random values in
.env. Use a password manager to generate at least 64 random letters and
digits for each. Keep debug off for the demo. Never share .env or print
expanded Compose configuration in support logs. Changing the password in
.env alone does not update an existing PostgreSQL role on a persistent volume.

```powershell
docker compose config --quiet
docker compose up --build -d --wait
docker compose ps
curl.exe -fsS http://127.0.0.1:8000/api/health
```

The backend migrates on startup. PostgreSQL listens on db:5432 inside
Compose and 127.0.0.1:5433 on the host by default. The API binds to host
loopback only. Use synthetic data and never save raw voice.

## Existing health contract

GET /api/health and /api/health/ are public. The view runs SELECT 1.
HTTP 200 returns the following JSON for the draft rules.

```json
{"status":"ok","service":"swasthyasetu","database":"ok","triage_rules":"draft"}
```

A database failure returns 503 with status "degraded" and database
"unavailable". POST returns 405. The rules field reflects loaded metadata,
not clinical validation. New REST views require authentication by default.
No patient or speech API is included in Phase 1.

## Verification

```powershell
docker compose exec -T backend python manage.py migrate --check
docker compose exec -T backend python manage.py makemigrations --check --dry-run
docker compose exec -T backend python manage.py test
docker compose exec -T backend python -m unittest discover -s /ai
```

Django creates a temporary test database. The AI tests use the read-only
development mount. The built image contains only the runtime AI files.
Use `docker compose stop` to pause the demo and keep the database.

This stack uses Django's development server over local HTTP. Before public
deployment, configure TLS, HTTPS redirects, HSTS and secure session and CSRF
cookies, then run `python manage.py check --deploy` in the target environment.
