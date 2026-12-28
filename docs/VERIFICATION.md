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

## Hosted acceptance

[GitHub Actions](https://github.com/ChrysoJoel/inkwell-cms/actions/runs/52252881093) ran 20 tests against PostgreSQL 16 and passed deployment checks. Render deployed the Docker image for 9e28320 to [Inkwell](https://inkwell-cms.onrender.com/). The database runs PostgreSQL 18 on Neon. The client confirmed TLS and repeated seeding preserved seven published stories.

Chrome verified the live health endpoint, hashed CSS, pagination, search, category filtering, sign-in, secure HttpOnly session cookies, administrator access to user management and logout. An Author created, previewed and edited a draft. A Reader could neither create nor preview it. The Author could not publish. An Editor published, archived and restored the article. Its public URL returned 404, 200, 404 and 404 respectively. The five audit events matched the operations. The three temporary accounts were disabled and their passwords invalidated.

HTTP redirected to HTTPS and the browser received HSTS. These checks cover the release workflow and do not constitute a penetration test or full accessibility audit.
