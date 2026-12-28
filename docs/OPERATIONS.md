# Configuration and troubleshooting

Run `sh scripts/setup.sh` once from the repository root. It creates a private .env with random hex credentials using OpenSSL. It leaves an existing file alone. Django reads the file with python-dotenv. Process variables take priority. Docker excludes .env and local virtual environments.

| Variable | Use |
|---|---|
| DEBUG | Defaults off. Compose forces true and binds to loopback. Keep false on Render. |
| SECRET_KEY | Stable private random value, at least 50 characters in production. Changing it invalidates sessions. |
| POSTGRES_USER, POSTGRES_DB, POSTGRES_PASSWORD | Compose initialization values. Use URL-safe values. Changing .env does not rotate credentials on an existing volume. |
| DATABASE_URL | Compose builds its own URL using host db. Native Python reads the localhost URL. On Render set the direct Neon PostgreSQL URL with sslmode=require or stronger. |
| ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS | Comma-separated hosts and full HTTPS origins respectively. Render's RENDER_EXTERNAL_HOSTNAME adds both automatically. |
| TRUST_PROXY_SSL_HEADER | Leave off unless a trusted proxy overwrites X-Forwarded-Proto. Render hostname enables proxy handling. Use a dedicated HTTPS domain because HSTS includes subdomains. |
| LOCAL_PORT, PORT | Local host port and Gunicorn container port, both default 8000. Render supplies PORT. |
| WEB_CONCURRENCY | Two local workers by default, one on Render with two threads and a 60-second timeout. |
| SEED_DEMO | Set to true to seed at startup. Blueprint enables this. Disable after initial setup if desired. |
| DEMO_AUTHOR_PASSWORD, DEMO_EDITOR_PASSWORD | Optional private local accounts only. Leave unset on public hosts. |

## Common problems

- **Connection refused** — Start Docker Desktop, check `docker compose ps` and `docker compose logs --tail 80 web db`. Wait for migrations and Gunicorn. Use `curl -f http://localhost:8000/healthz/` to check database reachability.
- **Database authentication fails** — Match .env to the credentials that initialized the volume. Keep the volume. Back up before migrating a populated installation and test restoring a copy first.
- **Port occupied** — Add LOCAL_PORT=8001 to .env, rerun Compose and use localhost:8001.
- **400, CSRF rejection or redirect loop** — Check hostnames, exact origins and proxy HTTPS handling. Reopen stale forms after login.
- **429** — Wait for Retry-After. Both login pages share eight POST attempts per normalized username per five minutes, including successful logins. A targeted user can be temporarily blocked. Add edge throttling for traffic spread across many usernames.
- **Missing CSS** — Rebuild the image and check collectstatic output. Check the hashed asset URL from the live HTML.
- **Cannot create a draft** — Assign Author or Editor in Django admin and create at least one category. Readers return to the journal.
- **Stale editor tab** — Reload before editing. Competing saves use last-write-wins. Activity records describe actions and do not store prior text.
