# Auth System — FastAPI + Angular + PostgreSQL

[🇬🇧 English version](README.md)

Готовая система аутентификации: регистрация пользователей,
подтверждение email и JWT-сессии с ротацией refresh-токенов.
Подходит как основа для собственных проектов.

## Возможности

- Регистрация по **имени пользователя**, **email** и **паролю**
- **Подтверждение email** одноразовой ссылкой (повторная отправка с ограничением частоты)
- **Вход** по имени пользователя или email
- **JWT access-токены** (короткоживущие, только в памяти) + **refresh-токены** в `httpOnly` cookie
- **Ротация refresh-токенов** и отзыв на сервере при выходе
- Автоматическое обновление токена в Angular (один refresh на параллельные запросы)
- Восстановление сессии после перезагрузки страницы
- Guards для страниц авторизованных пользователей и гостей

## Технологии

| Слой        | Технологии                                                |
|-------------|-----------------------------------------------------------|
| Бэкенд      | Python 3.12+, FastAPI, psycopg 3 (чистый SQL), Argon2, PyJWT |
| База данных | PostgreSQL 14+                                            |
| Фронтенд    | Angular (standalone-компоненты, сигналы, reactive forms)  |
| Почта       | Любой SMTP-сервер; [Mailpit](https://github.com/axllent/mailpit) для разработки |

## Структура проекта

```
.
├── sn-db/db/schema.sql      # схема базы данных
├── sn-server/               # бэкенд на FastAPI
│   ├── app/
│   │   ├── auth/            # роутер, сервис, схемы, JWT, зависимости
│   │   ├── config.py        # настройки из .env
│   │   ├── db.py            # пул соединений
│   │   ├── email.py         # отправка писем
│   │   └── main.py          # точка входа
│   ├── .env.example
│   └── requirements.txt
├── sn-angular/              # фронтенд на Angular
│   └── src/app/
│       ├── auth/            # сервис, interceptor, guards, страницы
│       └── profile/
└── docker-compose.yml       # необязательно: PostgreSQL + Mailpit
```

## Как это работает

### Регистрация и подтверждение почты
1. `POST /auth/register` создаёт пользователя с `is_verified = false`
   и случайный одноразовый токен. **В БД хранится только его SHA-256 хеш.**
2. Пользователь получает ссылку на фронтенд: `/verify-email?token=...`.
3. Страница отправляет токен на `POST /auth/verify-email`. Один атомарный
   `UPDATE` помечает токен использованным — дважды его применить невозможно.

Ссылка ведёт на фронтенд, а не на `GET`-эндпоинт API, потому что почтовые
сканеры открывают ссылки автоматически.

### Сессии
| Токен   | Формат                 | Срок    | Где хранится                    |
|---------|------------------------|---------|---------------------------------|
| Access  | JWT (HS256)            | 15 мин  | Только в памяти фронтенда       |
| Refresh | Случайная строка 256 бит | 30 дней | `httpOnly` cookie, хеш — в БД  |

- Access-токен передаётся в заголовке `Authorization: Bearer ...`.
- Когда он истекает, interceptor Angular вызывает `POST /auth/refresh`,
  получает новую пару (старый refresh отзывается) и повторяет запрос.
- `POST /auth/logout` отзывает refresh-токен в базе.

## Запуск

### Требования
- Python 3.12+
- Node.js 22 LTS+
- PostgreSQL 14+ (или Docker)

### 1. База данных и почтовый сервер

**Вариант A — Docker:**
```bash
docker compose up -d
```
Запустит PostgreSQL (схема применится автоматически) и Mailpit.

**Вариант B — вручную:**
создайте базу (например, `auth_system`), выполните в ней `sn-db/db/schema.sql`
(например, через Query Tool в pgAdmin) и запустите Mailpit
со [страницы релизов](https://github.com/axllent/mailpit/releases).

Веб-интерфейс Mailpit: http://localhost:8025

### 2. Бэкенд
```bash
cd sn-server
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env
```
Отредактируйте `.env`: укажите `DATABASE_URL` и сгенерируйте `JWT_SECRET`:
```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```
Запуск:
```bash
uvicorn app.main:app --reload
```
Документация API (Swagger): http://localhost:8000/docs

### 3. Фронтенд
```bash
cd sn-angular
npm install
npm start
```
Откройте http://localhost:4200

## Настройки

Все настройки бэкенда берутся из `sn-server/.env`:

| Переменная                     | По умолчанию                | Описание                                     |
|--------------------------------|-----------------------------|----------------------------------------------|
| `DATABASE_URL`                 | —                           | Строка подключения к PostgreSQL              |
| `FRONTEND_URL`                 | `http://localhost:4200`     | Origin для CORS и адрес для ссылок в письмах |
| `JWT_SECRET`                   | —                           | Секрет подписи JWT (держите в тайне!)        |
| `SMTP_HOST` / `SMTP_PORT`      | `localhost` / `1025`        | SMTP-сервер                                  |
| `SMTP_FROM`                    | `noreply@auth-system.local` | Адрес отправителя                            |
| `SMTP_USER` / `SMTP_PASSWORD`  | пусто                       | Логин и пароль SMTP                          |
| `SMTP_STARTTLS`/`SMTP_USE_TLS` | `false`                     | Шифрование SMTP                              |
| `ACCESS_TOKEN_TTL_MINUTES`     | `15`                        | Срок жизни access-токена                     |
| `REFRESH_TOKEN_TTL_DAYS`       | `30`                        | Срок жизни refresh-токена                    |
| `VERIFICATION_TOKEN_TTL_HOURS` | `24`                        | Срок действия ссылки подтверждения           |
| `RESEND_COOLDOWN_SECONDS`      | `60`                        | Минимальный интервал между письмами          |
| `COOKIE_SECURE`                | `false`                     | Передавать refresh-cookie только по HTTPS    |

Адрес API для фронтенда: `sn-angular/src/environments/environment*.ts`.

## API

| Метод | Эндпоинт                    | Авторизация   | Описание                                     |
|-------|-----------------------------|---------------|----------------------------------------------|
| POST  | `/auth/register`            | —             | Создать аккаунт, отправить письмо            |
| POST  | `/auth/verify-email`        | —             | Подтвердить email токеном                    |
| POST  | `/auth/resend-verification` | —             | Отправить новую ссылку                       |
| POST  | `/auth/login`               | —             | Получить access-токен и refresh-cookie       |
| POST  | `/auth/refresh`             | Cookie        | Ротация refresh, новый access-токен          |
| POST  | `/auth/logout`              | Cookie        | Отозвать refresh-токен                       |
| GET   | `/auth/me`                  | Bearer-токен  | Текущий пользователь                         |
| GET   | `/health`                   | —             | Проверка подключения к БД                    |

### Защита своих эндпоинтов
```python
from app.auth.deps import CurrentUserId

@router.get("/items")
async def my_items(user_id: CurrentUserId, conn: Conn):
    ...
```

## Безопасность

- Пароли хешируются **Argon2id**; хеши автоматически обновляются при входе.
- Токены подтверждения и refresh-токены хранятся только как **SHA-256 хеши**.
- Все SQL-запросы параметризованы.
- Вход выполняется за одинаковое время для существующих и несуществующих пользователей.
- Повторная отправка письма отвечает одинаково для любого email (нельзя узнать, кто зарегистрирован).
- Refresh-cookie: `httpOnly`, `SameSite=Strict`, `Path=/auth`.

## Перед выкладкой в продакшен

- [ ] Надёжный случайный `JWT_SECRET`
- [ ] HTTPS и `COOKIE_SECURE=true`
- [ ] Настоящий SMTP-сервер
- [ ] Фронтенд и API на одном сайте (например, API за `/api` через reverse proxy),
      иначе cookie с `SameSite=Strict` не будут отправляться
- [ ] Ограничение частоты запросов для `/auth/register`, `/auth/login`, `/auth/resend-verification`
- [ ] Периодическая очистка истёкших токенов:
  ```sql
  DELETE FROM email_verification_tokens WHERE expires_at < now() - interval '7 days';
  DELETE FROM refresh_tokens WHERE expires_at < now() - interval '7 days';
  ```

## Лицензия

[MIT](LICENSE)