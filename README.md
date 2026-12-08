# BlogScape

A full-stack blogging platform. Readers browse, search and read posts by category; signed-in writers publish, edit and delete their own posts using Markdown, add recommendations, and get a public profile page with a photo and bio.

**Live demo:** https://blogscape-web.onrender.com *(update with your own URL after deploying; the free tier sleeps when idle, so the first request can take up to a minute)*

| Home (signed in) | Profile | First-visit tour | Mobile |
| --- | --- | --- | --- |
| ![Home](docs/screenshot-home.png) | ![Profile](docs/screenshot-profile.png) | ![Tour](docs/screenshot-tour.png) | ![Mobile](docs/screenshot-mobile.png) |

## Architecture

```
┌───────────────────────┐   JSON over HTTPS    ┌──────────────────────────┐      ┌────────────┐
│ Frontend (static SPA) │ ───────────────────► │ Flask REST API           │ ───► │ PostgreSQL │
│ HTML + CSS + ES modules│ ◄─────────────────── │ JWT auth · validation    │      │ (SQLite    │
│ hash routing, no build │   Authorization:     │ rate limiting · CORS     │      │  locally)  │
└───────────────────────┘   Bearer <token>      └──────────────────────────┘      └────────────┘
```

| Layer | Tech |
| --- | --- |
| Frontend | Vanilla JavaScript (ES modules), hash router, hand-written CSS, inline SVG icon set, small safe Markdown renderer. No build step. |
| API | Python 3.12, Flask, Flask-SQLAlchemy, Flask-Migrate (Alembic), Flask-JWT-Extended, Flask-Limiter, Flask-CORS, gunicorn |
| Database | PostgreSQL in production, SQLite for local development and tests |
| Tests / CI | pytest (57 tests, run on both SQLite and Postgres in CI), Node's built-in test runner (11 tests), GitHub Actions |
| Hosting | Render (Blueprint in `render.yaml`): web service + static site + managed Postgres |

## Features

- **Accounts:** register with your name, username, email and password, plus an optional bio, location and profile picture. Sign in with username or email. Passwords are hashed and sessions are stateless JWTs.
- **Profiles:** every writer has a public page at `#/u/<username>` showing their photo, bio, location, join date, post count and recommendation count. Owners can edit it, replace or remove the photo, and write a post from there.
- **Recommendations:** signed-in readers can press **Recommend** on any post by another author. The profile's **Recommendations** tab lists the posts that person recommends (newest first), and each post shows how many people recommend it. You can't recommend your own post, and you can undo a recommendation at any time.
- **Posts:** create, read, update and delete; only the author can change or remove a post. Markdown with a live preview tab.
- **Discovery:** five categories with live counts, search and pagination. Signed-in users get a "Write a post" button at the top of the home and category pages.
- **Feed design:** every post is the same card, two per row (one on phones), showing category, title, excerpt, author, date, reading time and recommendation count. The whole card is clickable.
- **Guided tour:** on a first visit a spotlight tour (Next / Back / Skip, Esc to close) explains the main features. "Take the tour" in the sidebar replays it.
- **UX:** toasts, a responsive layout (collapsible sidebar on desktop, top bar on mobile), keyboard focus styles and reduced-motion support. Styling is deliberately plain and keeps the original green palette.
- **API quality:** consistent JSON errors, field-level validation messages, rate limiting on auth, profile updates and post creation.

## Project structure

```
backend/
  app/
    __init__.py      app factory (config, extensions, CORS, error handlers)
    config.py        development / production / testing config from env vars
    models.py        User, Post
    validators.py    request validation
    routes/          auth.py, posts.py, users.py (profiles, avatars), meta.py (health, categories)
    errors.py        JSON error handling
    cli.py           `flask seed`
  migrations/        Alembic migrations
  tests/             pytest suite
  seed_data.json     sample users and posts
  wsgi.py            gunicorn entry point
frontend/
  index.html  config.js  css/  js/  tests/
    js/  app.js (router, sidebar) views.js profile.js components.js tour.js icons.js markdown.js api.js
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

Open http://localhost:8080. The seeded account is `demo` / `demo12345`; the tour appears on your first visit (set `SEED_DEMO_PASSWORD` to change it).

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
| POST | `/auth/register` | – | `{display_name, username, email, password, bio?, location?, avatar?}` → `201 {token, user}` |
| POST | `/auth/login` | – | `{identifier, password}` (username or email) → `{token, user}` |
| GET | `/auth/me` | Bearer | Current user |
| GET | `/posts` | – | Query: `category`, `author`, `recommended_by`, `q`, `page`, `per_page` (max 50) → `{items, page, per_page, total, pages}`; each item has `recommend_count` |
| GET | `/posts/<id>` | optional | One post with full Markdown `content`, `recommend_count` and `recommended_by_me` (needs a token) |
| POST | `/posts` | Bearer | `{title, content, category}` → `201` |
| POST / DELETE | `/posts/<id>/recommend` | Bearer | Recommend / un-recommend another author's post (idempotent) → `{recommended, recommend_count}` |
| PUT | `/posts/<id>` | Bearer (owner) | Same body as create |
| DELETE | `/posts/<id>` | Bearer (owner) | `204` |
| GET | `/users/<username>` | – | Public profile: `{user, stats: {posts, recommendations}}` |
| GET | `/users/<username>/avatar` | – | Profile picture bytes (404 if none) |
| PUT | `/users/me` | Bearer | `{display_name, bio?, location?, avatar?}`; omit `avatar` to keep it, send `null` to remove it |
| GET | `/categories` | – | Categories with post counts |
| GET | `/health` | – | Liveness plus database check |

## Tests

```bash
cd backend && pytest          # (add TEST_DATABASE_URL=postgresql://... to run against Postgres) API: auth, profiles, avatars, recommendations, CRUD, permissions, validation, search, pagination, rate limiting, CORS
cd frontend && npm test       # Markdown renderer, including XSS cases
```

## Deploy to Render

1. Push this repository to GitHub.
2. In Render choose **New → Blueprint** and select the repo. It reads `render.yaml` and creates the database, API and static site.
3. If the service names `blogscape-api` / `blogscape-web` are taken, rename them in `render.yaml` and update `CORS_ORIGINS` and `API_URL` to the real URLs.
4. On start, the API applies migrations and loads the sample posts only if the database is empty.

If the API won't start, check the service logs first: a crash on boot also makes `flask db upgrade` fail with "No such command 'db'", and Render keeps serving the previous build.

Notes: Render's free Postgres database expires after a period of time (check their current terms); for a permanent demo use a free Neon or Supabase database and set `DATABASE_URL` yourself. The seeded `demo` password is generated by Render (see the service's environment tab); visitors can simply register their own account.

## Security notes

- Passwords are hashed with Werkzeug; the API never returns them. Emails are only returned to their owner.
- Profile pictures are resized to 256 px in the browser, then validated server-side: JPEG/PNG/WebP only (checked by file signature, never SVG), 120 KB maximum, stored in the database so they survive redeploys.
- Every write checks the JWT and ownership server-side; input is validated and length-limited.
- The API is JSON-only and uses Bearer tokens (no cookies), so classic CSRF does not apply.
- The frontend builds the DOM with text nodes; the only `innerHTML` is output of the Markdown renderer, which escapes all input first and only emits `http(s)` links.
- Rate limits protect login, registration and post creation. They are per process (in-memory), so use Redis if you scale out.
- The token is kept in `localStorage`, which is simple but readable by any script on the page; that is why the XSS protections above matter.

## Roadmap

Comments, post images, drafts, tags, following writers, an RSS feed, email verification and password reset, refresh tokens or HttpOnly cookies, and integration tests against Postgres.
