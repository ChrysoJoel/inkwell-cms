# Local verification

The Docker Desktop run used Apple Silicon, Python 3.12, Django 5.2.20, Gunicorn 27.0.1 and PostgreSQL 16. A separate Compose project and named volume kept the owner's database isolated.

| Check | Observed |
|---|---|
| Django suite | 20 passed on PostgreSQL and the same 20 on SQLite. Includes role assignment, ownership, filters, HTML escaping, CSRF, throttle expiry, rollback, category protection, visibility and history paging. |
| Schema | Fresh migrations applied, repeat migration had no work, no model drift. |
| Demo | Two seed runs produced seven public and two private articles. A browser-created draft brought the total to ten. |
| Restart | IDs, slugs, statuses and update timestamps matched for all ten rows after restarting web and db. |
| Chrome | Journal, detail, workspace and editor had no document overflow at 320, 375, 768 and 1440 px. Tested pagination, search, sign-in, create, save and preview, publish, archive, restore and logout. |
| Production simulation | Local proxy headers, DEBUG off, one worker. Deployment checks passed. HTTP redirected, health returned 200, HSTS and secure CSRF cookie present, hashed CSS served, private draft returned 404. |

![Mobile workspace](workspace.png)

## Repeat before release

Follow the README setup and test commands in an isolated checkout. Seed twice, create a draft and record its title. Run `docker compose restart db web`, wait for health and confirm the same draft and events remain. Repeat the Chrome flow with separate Author and Editor sessions. Try a protected URL signed out. Confirm archived articles disappear from public search and detail.

GitHub-hosted execution, real TLS termination, Render startup and Neon connectivity require a separately authorized release. Repeat the deployment guide's live checks before sharing links. The local checks do not constitute a penetration test or full accessibility audit.
