# BlogScape

A full-stack blogging platform. Readers browse, search and read posts by category; signed-in writers publish, edit and delete their own posts using Markdown.

**Live Demo:** https://blogscape-web.onrender.com/

| Home (signed in) | Profile | First-visit tour | Mobile |
| --- | --- | --- | --- |
| ![Home](docs/screenshot-home.png) | ![Profile](docs/screenshot-profile.png) | ![Tour](docs/screenshot-tour.png) | ![Mobile](docs/screenshot-mobile.png) |

## Architecture

```
┌────────────────────────┐   JSON over HTTPS    ┌──────────────────────────┐      ┌────────────┐
│ Frontend (static SPA)  │ ───────────────────► │ Flask REST API           │ ───► │ PostgreSQL │
│ HTML + CSS + ES modules│ ◄─────────────────── │ JWT auth · validation    │      │ (SQLite    │
│ hash routing, no build │   Authorization:     │ rate limiting · CORS     │      │  locally)  │
└────────────────────────┘   Bearer <token>     └──────────────────────────┘      └────────────┘
```

### Production URLs

- Frontend: https://blogscape-web.onrender.com/
- Backend API: https://blogscape-api.onrender.com/
- Database: Managed PostgreSQL on Render
- API Health Check: https://blogscape-api.onrender.com/api/health

| Layer | Tech |
| --- | --- |
| Frontend | Vanilla JavaScript (ES modules), hash router, hand-written CSS, small safe Markdown renderer. No build step. |
| API | Python 3.12, Flask, Flask-SQLAlchemy, Flask-Migrate (Alembic), Flask-JWT-Extended, Flask-Limiter, Flask-CORS, gunicorn |
| Database | PostgreSQL in production, SQLite for local development and tests |
| Tests / CI | pytest (35 tests), Node's built-in test runner (11 tests), GitHub Actions |
| Hosting | Render (Blueprint in `render.yaml`): web service + static site + managed Postgres |

## Features

- Register, sign in and sign out (passwords hashed, stateless JWT sessions)
- Create, read, update and delete posts; only the author can change or remove a post
- Five categories with live post counts, full-text search, pagination
- Markdown posts with a live preview tab; output is HTML-escaped before rendering
- Reading time and excerpts that never cut mid-word
- Responsive layout (collapsible sidebar on desktop, top bar on mobile), keyboard focus styles, reduced-motion support
- Consistent JSON errors, field-level validation messages, rate limiting on auth and post creation

## Project structure

```
backend/
  app/
    __init__.py      app factory (config, extensions, CORS, error handlers)
    config.py        development / production / testing config from env vars
    models.py        User, Post
    validators.py    request validation
    routes/          auth.py, posts.py, meta.py (health, categories)
    errors.py        JSON error handling
    cli.py           `flask seed`
  migrations/        Alembic migrations
  tests/             pytest suite
  seed_data.json     sample users and posts
  wsgi.py            gunicorn entry point
frontend/
  index.html  config.js  css/  js/  assets/  tests/
render.yaml          deployment blueprint
.github/workflows/   CI
```

**1. API (Windows)**

Open Command Prompt or the VS Code terminal:

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env
```

Edit `.env` and set your `SECRET_KEY`.

Then run:

```bash
flask --app wsgi db upgrade
flask --app wsgi seed
flask --app wsgi run --port 5000
```

**2. Frontend (in a second terminal)**

```bash
cd frontend
python -m http.server 8080
```

Open http://localhost:8080.

The seeded account is `demo` / `demo12345`.


## Configuration

| Variable | Used by | Notes |
| --- | --- | --- |
| `APP_ENV` | API | `development` (default), `production` or `testing` |
| `SECRET_KEY` | API | **Required in production.** Also signs JWTs |
| `DATABASE_URL` | API | **Required in production.** Empty in development = local SQLite |
| `CORS_ORIGINS` | API | Comma-separated frontend origins allowed to call the API |
| `JWT_EXPIRES_HOURS` | API | Session length, default 24 |
| `SEED_DEMO_PASSWORD` | API | Password for the seeded `demo` user |
| `RATELIMIT_STORAGE_URI` | API | Default `memory://`; use Redis for multi-instance setups |
| `window.BLOGSCAPE_API_URL` | Frontend | Set in `frontend/config.js` (generated from `API_URL` on Render) |

## API reference

Base path `/api`. Errors always look like `{"error": {"code": "...", "message": "...", "fields": {...}}}`.

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| POST | `/auth/register` | – | `{username, email, password}` → `201 {token, user}` |
| POST | `/auth/login` | – | `{identifier, password}` (username or email) → `{token, user}` |
| GET | `/auth/me` | Bearer | Current user |
| GET | `/posts` | – | Query: `category`, `q`, `page`, `per_page` (max 50) → `{items, page, per_page, total, pages}` |
| GET | `/posts/<id>` | – | One post including full Markdown `content` |
| POST | `/posts` | Bearer | `{title, content, category}` → `201` |
| PUT | `/posts/<id>` | Bearer (owner) | Same body as create |
| DELETE | `/posts/<id>` | Bearer (owner) | `204` |
| GET | `/categories` | – | Categories with post counts |
| GET | /api/health | – | Liveness plus database check

All API endpoints are prefixed with `/api`.

## Tests

### Backend

```bash
cd backend
pytest
```

The backend test suite covers authentication, CRUD operations, ownership permissions, validation, search, pagination, rate limiting and CORS.

### Frontend

```bash
cd frontend
npm test
```

The frontend test suite covers the Markdown renderer, including XSS protection.

## Deployment

BlogScape is deployed on Render using three separate services:

| Service | Technology | Deployment |
|---|---|---|
| Frontend | Static Site | [blogscape-web](https://blogscape-web.onrender.com/) |
| Backend | Flask + Gunicorn | [blogscape-api](https://blogscape-api.onrender.com/) |
| Database | PostgreSQL | Managed database on Render |

### Deploy your own instance

1. Push the repository to GitHub.
2. Create a new Blueprint on Render.
3. Connect your GitHub repository.
4. Render reads `render.yaml` and provisions the required services.
5. Configure the required environment variables, including `SECRET_KEY`, `DATABASE_URL`, `CORS_ORIGINS` and `API_URL`.
6. Deploy and verify the backend using `/api/health`.

The backend applies database migrations and seeds sample data when the database is empty.

**Note:** Render's free web services may spin down after inactivity, causing slower initial requests. Check the current database plan and retention terms before using the free tier for permanent storage.