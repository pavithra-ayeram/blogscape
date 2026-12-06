# BlogScape

A full-stack blogging platform. Readers browse, search and read posts by category; signed-in writers publish, edit and delete their own posts using Markdown.

**Live demo:** https://blog-website-xdds.onrender.com

![Home page](docs/screenshot-home.png)

## Architecture

```
┌────────────────────────┐   JSON over HTTPS    ┌──────────────────────────┐      ┌────────────┐
│ Frontend (static SPA)  │ ───────────────────► │ Flask REST API           │ ───► │ PostgreSQL │
│ HTML + CSS + ES modules│ ◄─────────────────── │ JWT auth · validation    │      │ (SQLite    │
│ hash routing, no build │   Authorization:     │ rate limiting · CORS     │      │  locally)  │
└────────────────────────┘   Bearer <token>     └──────────────────────────┘      └────────────┘
```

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

## Run it locally

You need Python 3.12+ and (for the frontend tests) Node 20+.

**1. API**

```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                                    # edit SECRET_KEY
flask --app wsgi db upgrade                             # create the tables
flask --app wsgi seed                                   # optional sample data
flask --app wsgi run --port 5000
```

**2. Frontend** (in a second terminal)

```bash
cd frontend
python3 -m http.server 8080
```

Open http://localhost:8080. The seeded account is `demo` / `demo12345` (set `SEED_DEMO_PASSWORD` to change it).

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
| GET | `/health` | – | Liveness plus database check |

## Tests

```bash
cd backend && pytest          # API: auth, CRUD, permissions, validation, search, pagination, rate limiting, CORS
cd frontend && npm test       # Markdown renderer, including XSS cases
```

## Deploy to Render

1. Push this repository to GitHub.
2. In Render choose **New → Blueprint** and select the repo. It reads `render.yaml` and creates the database, API and static site.
3. If the service names `blogscape-api` / `blogscape-web` are taken, rename them in `render.yaml` and update `CORS_ORIGINS` and `API_URL` to the real URLs.
4. On start, the API applies migrations and loads the sample posts only if the database is empty.

Notes: Render's free Postgres database expires after a period of time (check their current terms); for a permanent demo use a free Neon or Supabase database and set `DATABASE_URL` yourself. The seeded `demo` password is generated by Render (see the service's environment tab); visitors can simply register their own account.

## Security notes

- Passwords are hashed with Werkzeug; the API never returns them.
- Every write checks the JWT and ownership server-side; input is validated and length-limited.
- The API is JSON-only and uses Bearer tokens (no cookies), so classic CSRF does not apply.
- The frontend builds the DOM with text nodes; the only `innerHTML` is output of the Markdown renderer, which escapes all input first and only emits `http(s)` links.
- Rate limits protect login, registration and post creation. They are per process (in-memory), so use Redis if you scale out.
- The token is kept in `localStorage`, which is simple but readable by any script on the page; that is why the XSS protections above matter.

## Roadmap

Comments, image uploads, drafts, tags, an RSS feed, refresh tokens or HttpOnly cookies, and integration tests against Postgres.
