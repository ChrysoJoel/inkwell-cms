# Inkwell — Content Management System

A server-rendered editorial CMS for creating, editing, publishing and archiving website articles. Built with HTML5, responsive CSS, Python 3.12, Django 5.2 LTS and PostgreSQL (16 locally and in CI, 18 on Neon). No JavaScript framework or separate frontend build is required.

**[Read the live journal](https://inkwell-cms.onrender.com/)** · [GitHub repository](https://github.com/ChrysoJoel/inkwell-cms) · [Continuous integration](https://github.com/ChrysoJoel/inkwell-cms/actions/workflows/ci.yml)

Browse without signing in. Try searching for “database” or filtering by Engineering. The first visit after inactivity can take about a minute while the free service wakes up. Editorial accounts are private.

![Journal on desktop](docs/journal.png)

[Architecture and interview guide](docs/ARCHITECTURE.md) · [Operations and troubleshooting](docs/OPERATIONS.md) · [Verification](docs/VERIFICATION.md) · [Deployment](docs/DEPLOYMENT.md)

## Features

- Public journal: published articles only, article detail pages, search by title/summary/body, category filtering, pagination.
- Editorial workspace: article totals, private previews, draft creation, editing, publication, archive and restore, status filters and an activity log.
- Category management: create, rename, delete empty categories; foreign-key protection for categories in use.
- Staff authentication using Django sessions, password hashing, CSRF protection, permissions checked on the server.
- Django administration for creating users and assigning groups; editorial writes go through the custom workspace rather than Django admin.
- PostgreSQL constraints, migrations, transactional workflow updates, stable article URLs, and demo content.
- Docker Compose for local development, Gunicorn/WhiteNoise for hosting, Render blueprint, GitHub Actions CI.

## 1. Run locally (recommended — Docker Desktop)

On macOS, install/open Docker Desktop. Clone the repository, open Terminal inside `inkwell-cms`, then run:

```bash
sh scripts/setup.sh  # uses OpenSSL, preserves existing .env
docker compose up --build -d
docker compose logs -f web
```

Wait until Gunicorn starts listening on port 8000. Press Ctrl+C to exit log viewing (containers remain running). Open **http://localhost:8000/**. Seed content and create an administrator:

```bash
docker compose exec web python manage.py seed_demo
docker compose exec web python manage.py createsuperuser
```

Enter your own username, email (optional) and strong password. Sign in at http://localhost:8000/accounts/login/ to open the editorial workspace. Visit http://localhost:8000/admin/ for account management.

To stop and restart without deleting data:

```bash
docker compose stop
docker compose up -d
```

After changing source code, rebuild with `docker compose up --build -d`. The PostgreSQL volume survives normal stops and `docker compose down`. **Do not use `docker compose down -v` unless you intend to delete local data.** If port 8000 is occupied, set `LOCAL_PORT=8001` in `.env` and browse port 8001. The local credentials and DEBUG settings are intentionally for local use only.

## 2. Alternative: Python virtual environment

Use Python 3.12 and a running PostgreSQL server with a database `cms` and login role `cms` (password of your choice). Update `.env` with that server's URL, percent-encoding special characters in the URL password. Do not use the same database as your production service.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
sh scripts/setup.sh  # only if .env does not already exist
# Edit DATABASE_URL in .env to match your PostgreSQL server.
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/. `runserver` is for development only. Docker Compose's database is internal to the Docker network; for this alternative use a separately running PostgreSQL instance accessible to your Python process.

## 3. Role-based access

| Action | Reader | Author | Editor | Administrator |
|---|---|---|---|---|
| Browse/search public articles | Yes | Yes | Yes | Yes |
| Create draft | No | Yes | Yes | Yes |
| Preview/edit own draft | No | Yes | Yes | Yes |
| Preview own published/archived content | Public only | Yes | Yes | Yes |
| Edit other authors or published/archived articles | No | No | Yes | Yes |
| Publish/archive/restore | No | No | Yes | Yes |
| Manage categories | No | No | Yes | Yes |
| Manage users and roles | No | No | No | Yes |

Groups `Author` and `Editor` are created by a data migration. Sign in at `/admin/` as your superuser, choose Users > Add user, set a password, then assign the appropriate group on the user detail page. Keep staff/superuser unchecked for normal authors/editors. An active staff superuser is the Administrator; ungrouped ordinary accounts are Readers. If both groups are assigned, Editor takes precedence. There is no public registration. Optional `DEMO_AUTHOR_PASSWORD` and `DEMO_EDITOR_PASSWORD` variables can create private accounts (`demo-author`, `demo-editor`) when running `seed_demo`. Passwords must pass Django validators; existing accounts are not modified. Do not publish write credentials on GitHub or on a resume.

## 4. Test the project

Run against the local Docker PostgreSQL server:

```bash
docker compose exec web python manage.py check
docker compose exec web python manage.py makemigrations --check --dry-run
docker compose exec web python manage.py test --verbosity 2
```

The Django test runner creates a separate test database; the local Docker PostgreSQL user can create databases. Never run the test suite against your hosted production connection. Optional fast SQLite tests after installing dependencies (not a substitute for PostgreSQL tests):

```bash
DEBUG=true python manage.py test --settings=config.test_settings --verbosity 2
```

GitHub Actions is configured to run the PostgreSQL test suite, migration consistency check, seeding twice, and static collection on each push and pull request. See `docs/VERIFICATION.md` for the manual smoke checklist and actual validation status.

## 5. Deploy for a recruiter demo

Recommended: Render (Docker web service) + Neon (managed PostgreSQL). HTML/CSS and Python are served by the same application; no Vercel service is needed. See **[Deployment guide](docs/DEPLOYMENT.md)** for the step-by-step instructions. Free plans are quota-limited and can sleep; do not promise always-on access.

## 6. Understand the project

```text
inkwell-cms/
├── config/                      # Django project configuration
│   ├── settings.py              # Environment, database, security, static files
│   ├── urls.py                  # Root routes, login/logout, admin
│   ├── wsgi.py                  # Gunicorn entry point
│   └── test_settings.py         # Optional fast SQLite tests
├── articles/                    # Django application / editorial domain
│   ├── models.py                # Category, Article, ArticleEvent
│   ├── forms.py                 # Input validation
│   ├── permissions.py           # Central role/ownership rules
│   ├── selectors.py             # ORM read queries and filters
│   ├── services.py              # Transactions and write/business logic
│   ├── views.py                 # HTTP request/response handlers
│   ├── urls.py                  # Route mapping
│   ├── admin.py                 # Django admin inspection
│   ├── migrations/              # Database schema and groups
│   ├── management/commands/     # Sample content seed command
│   └── tests/                   # Automated tests
├── templates/                   # Server-rendered HTML
├── static/css/site.css           # Responsive CSS
├── scripts/start.sh              # Migrate, collect static, start Gunicorn
├── .github/workflows/ci.yml      # PostgreSQL CI
├── compose.yaml                 # Local web and database services
├── Dockerfile                   # Application image
├── render.yaml                  # Free web-service blueprint
├── .env.example                 # Local config example (no production secrets)
└── docs/                        # Deployment, architecture, verification
```

See [Architecture and interview walkthrough](docs/ARCHITECTURE.md) for the request flow, tables and design decisions.

## 7. Portfolio description

**Inkwell | Content Management System** — Designed and implemented a Django-based editorial platform with PostgreSQL, enabling article creation, editing, publishing and archiving. Implemented role-based authorization, category management, search, pagination, transactional publication workflows and audit history. Deployed Dockerized Django on Render with Neon PostgreSQL and a 20-test GitHub Actions workflow.

Articles use escaped plain text. The public demo has no open registration or shared staff credentials.
