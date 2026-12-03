# Auth System — FastAPI + Angular + PostgreSQL

[🇷🇺 Русская версия](README.ru.md)

A ready-to-use, production-minded authentication system: user registration,
email confirmation and JWT sessions with refresh-token rotation.
Use it as a starting point for your own projects.

## Features

- Registration with **username**, **email** and **password**
- **Email confirmation** via one-time links (resend with cooldown)
- **Login** by username or email
- **JWT access tokens** (short-lived, kept in memory) + **refresh tokens** in an `httpOnly` cookie
- **Refresh-token rotation** and server-side revocation on logout
- Automatic token refresh in Angular (one refresh for parallel requests)
- Session restore after page reload
- Route guards for authenticated and guest pages

## Tech stack

| Layer    | Technology                                                |
|----------|-----------------------------------------------------------|
| Backend  | Python 3.12+, FastAPI, psycopg 3 (raw SQL), Argon2, PyJWT |
| Database | PostgreSQL 14+                                            |
| Frontend | Angular (standalone components, signals, reactive forms)  |
| Email    | Any SMTP server; [Mailpit](https://github.com/axllent/mailpit) for development |

## Project structure

```
.
├── sn-db/db/schema.sql      # database schema
├── sn-server/               # FastAPI backend
│   ├── app/
│   │   ├── auth/            # router, service, schemas, JWT, dependencies
│   │   ├── config.py        # settings from .env
│   │   ├── db.py            # connection pool
│   │   ├── email.py         # SMTP sending
│   │   └── main.py          # app entry point
│   ├── .env.example
│   └── requirements.txt
├── sn-angular/              # Angular frontend
│   └── src/app/
│       ├── auth/            # service, interceptor, guards, pages
│       └── profile/
└── docker-compose.yml       # optional PostgreSQL + Mailpit
```

## How it works

### Registration and email confirmation
1. `POST /auth/register` creates a user with `is_verified = false`
   and a random one-time token. **Only its SHA-256 hash is stored.**
2. The user receives a link to the frontend: `/verify-email?token=...`.
3. The page sends the token to `POST /auth/verify-email`. A single atomic
   `UPDATE` marks the token as used, so it can never be used twice.

The link points to the frontend (not to a `GET` API endpoint) because email
scanners open links automatically.

### Sessions
| Token   | Format             | Lifetime | Stored in                         |
|---------|--------------------|----------|-----------------------------------|
| Access  | JWT (HS256)        | 15 min   | Frontend memory only              |
| Refresh | Random 256-bit str | 30 days  | `httpOnly` cookie, hash in the DB |

- The access token is sent as `Authorization: Bearer ...`.
- When it expires, the Angular interceptor calls `POST /auth/refresh`,
  gets a new pair (the old refresh token is revoked) and retries the request.
- `POST /auth/logout` revokes the refresh token in the database.

## Getting started

### Prerequisites
- Python 3.12+
- Node.js 22 LTS+
- PostgreSQL 14+ (or Docker)

### 1. Database and mail server

**Option A — Docker:**
```bash
docker compose up -d
```
Starts PostgreSQL (schema is applied automatically) and Mailpit.

**Option B — manual:**
create a database (e.g. `auth_system`), run `sn-db/db/schema.sql`
in it (for example via pgAdmin Query Tool) and start Mailpit
from its [releases page](https://github.com/axllent/mailpit/releases).

Mailpit web UI: http://localhost:8025

### 2. Backend
```bash
cd sn-server
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env
```
Edit `.env`: set `DATABASE_URL` and generate `JWT_SECRET`:
```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```
Run:
```bash
uvicorn app.main:app --reload
```
API docs (Swagger): http://localhost:8000/docs

### 3. Frontend
```bash
cd sn-angular
npm install
npm start
```
Open http://localhost:4200

## Configuration

All backend settings are read from `sn-server/.env`:

| Variable                       | Default                     | Description                                  |
|--------------------------------|-----------------------------|----------------------------------------------|
| `DATABASE_URL`                 | —                           | PostgreSQL connection string                 |
| `FRONTEND_URL`                 | `http://localhost:4200`     | CORS origin and base URL for email links     |
| `JWT_SECRET`                   | —                           | Secret for signing JWTs (keep it private!)   |
| `SMTP_HOST` / `SMTP_PORT`      | `localhost` / `1025`        | SMTP server                                  |
| `SMTP_FROM`                    | `noreply@auth-system.local` | Sender address                               |
| `SMTP_USER` / `SMTP_PASSWORD`  | empty                       | SMTP credentials                             |
| `SMTP_STARTTLS`/`SMTP_USE_TLS` | `false`                     | SMTP encryption                              |
| `ACCESS_TOKEN_TTL_MINUTES`     | `15`                        | Access token lifetime                        |
| `REFRESH_TOKEN_TTL_DAYS`       | `30`                        | Refresh token lifetime                       |
| `VERIFICATION_TOKEN_TTL_HOURS` | `24`                        | Email confirmation link lifetime             |
| `RESEND_COOLDOWN_SECONDS`      | `60`                        | Minimum interval between confirmation emails |
| `COOKIE_SECURE`                | `false`                     | Send the refresh cookie over HTTPS only      |

Frontend API URL: `sn-angular/src/environments/environment*.ts`.

## API

| Method | Endpoint                    | Auth          | Description                                  |
|--------|-----------------------------|---------------|----------------------------------------------|
| POST   | `/auth/register`            | —             | Create an account, send confirmation email   |
| POST   | `/auth/verify-email`        | —             | Confirm email with a token                   |
| POST   | `/auth/resend-verification` | —             | Send a new confirmation link                 |
| POST   | `/auth/login`               | —             | Get access token + refresh cookie            |
| POST   | `/auth/refresh`             | Cookie        | Rotate refresh token, get new access token   |
| POST   | `/auth/logout`              | Cookie        | Revoke refresh token                         |
| GET    | `/auth/me`                  | Bearer token  | Current user                                 |
| GET    | `/health`                   | —             | Database health check                        |

### Protecting your own endpoints
```python
from app.auth.deps import CurrentUserId

@router.get("/items")
async def my_items(user_id: CurrentUserId, conn: Conn):
    ...
```

## Security notes

- Passwords are hashed with **Argon2id**; hashes are upgraded automatically on login.
- Verification and refresh tokens are stored as **SHA-256 hashes** only.
- All SQL uses parameterized queries.
- Login takes the same time for existing and non-existing users.
- Resend endpoint gives the same response for any email (no user enumeration).
- Refresh cookie: `httpOnly`, `SameSite=Strict`, `Path=/auth`.

## Production checklist

- [ ] Strong random `JWT_SECRET`
- [ ] HTTPS and `COOKIE_SECURE=true`
- [ ] Real SMTP server
- [ ] Frontend and API on the same site (e.g. API behind `/api` via a reverse proxy),
      otherwise `SameSite=Strict` cookies will not be sent
- [ ] Rate limiting for `/auth/register`, `/auth/login`, `/auth/resend-verification`
- [ ] Periodic cleanup of expired tokens:
  ```sql
  DELETE FROM email_verification_tokens WHERE expires_at < now() - interval '7 days';
  DELETE FROM refresh_tokens WHERE expires_at < now() - interval '7 days';
  ```

## License

[MIT](LICENSE)