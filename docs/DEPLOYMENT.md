# Deployment: Render + Neon

Target: public HTTPS journal with private editorial login. Render's free service can sleep after 15 minutes and take roughly a minute to wake. Render's free PostgreSQL expires after 30 days; use a separate Neon project instead. Free plans and quotas can change. See https://render.com/docs/free and https://neon.com/pricing. The [live service](https://inkwell-cms.onrender.com/) already exists. The following setup steps are for a new installation. The live service uses the Dockerfile on main, automatic deployments and the existing dedicated Inkwell Neon project.

## A. Push to GitHub

This project already uses Git. Before publishing, review `git status --short`, `git diff`, the staged diff and repository history for credentials. Confirm the remote with `git remote -v` and publish only after approval. Require a green Django PostgreSQL workflow for the chosen revision.

## B. Create the hosted database

1. Sign in at https://neon.com/ and create a free PostgreSQL project in a suitable region.
2. Open the connection dialog and choose a direct (non-pooled) connection for migrations. Copy the full `postgresql://...` connection string; keep `sslmode=require` and any other provider parameters. Keep this URL secret.
3. The default Neon database/role is sufficient. Use a separate database for development; never point tests at production.

## C. Deploy the web service

1. Sign in at https://dashboard.render.com/ and connect your GitHub repository.
2. Select **New > Blueprint**, choose the repository and review `render.yaml`. Enter the Neon connection string when asked for `DATABASE_URL`. Keep the instance type Free. Generate a secret locally with `python -c 'import secrets; print(secrets.token_urlsafe(64))'` and enter it when asked for `SECRET_KEY`; `DEBUG=false` is explicit. `SEED_DEMO=true` creates public sample articles on startup, and the seed is idempotent (does not overwrite edits).
3. Apply the blueprint. The Dockerfile installs packages, and startup runs migrations, collects static files and starts Gunicorn on the provider's port. Render's `RENDER_EXTERNAL_HOSTNAME` is automatically added to allowed hosts and CSRF trusted origins.
4. Open the actual URL in the service dashboard after a successful deploy. Check `/healthz/` returns `{"status":"ok"}`. The homepage should show seven seeded articles. Staff login uses `/accounts/login/`.

If using manual deployment instead: New > Web Service, choose repo, select Docker runtime and Free instance, health check `/healthz/`. Add `DEBUG=false`, `DATABASE_URL` (Neon URL), a unique `SECRET_KEY` at least 50 characters (generate using `python -c 'import secrets; print(secrets.token_urlsafe(64))'`), `SEED_DEMO=true`, and `WEB_CONCURRENCY=1`. Use default Docker build/start commands. Render provides `PORT` and hostname. For a custom domain, configure `ALLOWED_HOSTS` (hostnames only) and `CSRF_TRUSTED_ORIGINS` (HTTPS URLs).

## D. Create your administrator securely

Free Render instances may not provide interactive shell access. With Python dependencies installed locally, use a one-off local terminal command against the hosted database (not your local Docker database). Avoid committing or pasting secrets into screenshots. On macOS zsh, in the activated virtualenv:

```bash
read -s 'DATABASE_URL?Hosted database URL: '; echo
export DATABASE_URL
read -s 'SECRET_KEY?Temporary strong secret (50+ chars): '; echo
export SECRET_KEY
export DEBUG=false ALLOWED_HOSTS=localhost
python manage.py createsuperuser
unset DATABASE_URL SECRET_KEY DEBUG ALLOWED_HOSTS
```

Use a new temporary random secret for the command; it does not need to match the web server secret because `createsuperuser` stores a password hash, not a session. The server itself must retain its own stable secret. This command assumes the deployment already ran migrations. If remote database access is restricted, configure access using the provider's approved mechanism. Sign in at `/admin/` and create private Author and Editor users.

## E. Recruiter handoff and verification

- Public journal requires no credentials. Share that link and the GitHub repository.
- Demonstrate administration over a screen share using a local database. For hands-on access, use a disposable isolated copy with an expiring invitation handled privately and deactivate the account immediately afterwards. Never publish an admin password. For public write access, build a separately isolated, resettable demo first; this project does not implement public sandbox accounts.
- Smoke test the live URL from an incognito browser: search, pagination, article detail, staff login, create a draft, publish, archive and restore. Verify that an Author cannot publish or edit another author's draft. Check HTTPS and stylesheet load. Confirm drafts are not public.
- Locally (with production variables, allowed hostname, and production secret configured) run `python manage.py check --deploy`. Verify backups and monitor logs. Do not use DEBUG=true on the public site. Free hosts can restart; content persists in PostgreSQL, not container storage.
- If a deployment fails: inspect Render build/runtime logs, confirm the database connection string and TLS settings, migrations, and allowed hosts. The bundled startup script exits if a migration fails rather than launching a broken app.
