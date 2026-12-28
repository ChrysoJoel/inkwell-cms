# Architecture and code walkthrough

## Django's MVT pattern

Django uses Model–View–Template. A Django view handles the HTTP request (roughly a Spring MVC controller); a template renders HTML. Models define persistence. This project adds explicit services and selectors to keep views short and separate writes from reads.

```mermaid
flowchart TD
    A[Browser: HTML forms] --> B[urls.py: route mapping]
    B --> C[views.py: HTTP handler]
    C --> D[forms.py: validate input]
    C --> E[permissions.py: authorize]
    D --> F[services.py: transactional writes]
    E --> F
    C --> G[selectors.py: filtered reads]
    F --> H[models.py: Django ORM]
    G --> H
    H --> I[(PostgreSQL)]
    C --> J[templates: HTML response]
```

## Database

- Django `auth_user`: user accounts and password hashes; groups via Django's many-to-many tables.
- `articles_category`: unique name and slug; one category has many articles.
- `articles_article`: author FK, category FK, title, unique slug, summary, body, status, created/updated/published timestamps. Foreign keys protect linked users/categories. A check constraint prevents published rows without publication dates; indexed status/publication timestamp supports public listing.
- `articles_articleevent`: activity records, optional actor, action and timestamp. One article has many events.

## Walk through creating and publishing an article

1. `GET /workspace/articles/new/` routes to `article_create` in `views.py`.
2. Django session middleware identifies the signed-in user; `can_manage` checks Author/Editor/Admin.
3. The template displays `ArticleForm`. The POST includes a CSRF token, and form validation checks required fields and category.
4. `create_article` in `services.py` sets the authenticated author, unique slug and draft status, saves the article and writes an activity event in the same transaction. Client-supplied status/author fields are ignored.
5. An Editor uses `POST /workspace/articles/<id>/status/publish/`. The service verifies authorization, locks the row using `select_for_update`, validates the transition, records a publication timestamp and writes an audit event.
6. The public `home` view calls `public_articles`, which excludes non-published and future-dated rows. Django's paginator returns six articles per page; the template displays them. The same visibility rules apply to direct public URLs.

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Published: Editor publishes
    Published --> Archived: Editor archives
    Archived --> Draft: Editor restores
```

Article deletion is intentionally omitted in favor of archiving. Editors can edit any article, including published ones; authors can edit only their own drafts. Restoring resets publication date; republishing sets a new one. No separate approval queue or scheduled publication is implemented. Article text is escaped and rendered as paragraphs rather than trusted HTML.

## Main routes

| Method | Route | Purpose |
|---|---|---|
| GET | `/` | Public search/list |
| GET | `/articles/<slug>/` | Published article |
| GET/POST | `/accounts/login/` | Authenticate |
| POST | `/accounts/logout/` | End session |
| GET | `/workspace/` | Editorial dashboard |
| GET/POST | `/workspace/articles/new/` | Create draft |
| GET/POST | `/workspace/articles/<id>/edit/` | Edit authorized content |
| GET | `/workspace/articles/<id>/preview/` | Private preview and log |
| POST | `/workspace/articles/<id>/status/<action>/` | Publish/archive/restore |
| GET | `/workspace/categories/` | List categories |
| GET/POST | `/workspace/categories/new/` | Create category |
| GET/POST | `/workspace/categories/<id>/edit/` | Edit category |
| POST | `/workspace/categories/<id>/delete/` | Delete empty category |
| GET | `/healthz/` | Database connectivity |

## Interview preparation

**What is an ORM?** Django maps Python models to relational database tables; QuerySets express SQL operations without manual SQL concatenation. Migrations version database schema changes.

**Authentication vs authorization?** Authentication identifies the user; authorization checks whether their role and ownership allow the operation. Hidden UI buttons alone are insufficient.

**Why use atomic transactions?** If an audit insert fails, the article update should roll back too. PostgreSQL row locking serializes competing workflow changes. Ordinary editor text edits use last-write-wins; the project does not implement optimistic version checks.

**What prevents unauthorized publication?** The public selector filters by status/date; state-changing views require POST and CSRF; the service independently checks editor/admin role and legal state transitions.

**Why `select_related`?** It fetches foreign-key objects in the same query instead of separate queries for every row.

**How is search implemented?** Case-insensitive matching across title, summary and body using `Q` objects with OR, followed by category/status filtering and pagination. It is adequate for a small CMS, not optimized PostgreSQL full-text search.

**What does WhiteNoise do?** It serves collected static CSS and admin assets in production without a separate frontend host. Gunicorn runs the WSGI application. PostgreSQL stores persistent data.

**How does deployment differ from development?** Production disables DEBUG, requires an external PostgreSQL URL and strong secret, restricts hosts, enables secure cookies and HTTPS, and starts Gunicorn rather than `runserver`.

## Authentication and private reads

Django authenticates against hashed passwords and stores sessions in PostgreSQL with an eight-hour lifetime. LoginWindow stores an HMAC key, attempt count and indexed expiration. Middleware reserves attempts transactionally before authentication, so Gunicorn workers share a budget. The next login POST clears expired windows. No forwarded client IP is trusted for this decision.

The custom AdminSite requires an active staff superuser even when another account has individual model permissions. The workspace filters rows by author before aggregating totals. Search and status filters affect the result list only. Preview authorizes each request and pages the newest actions first, 20 at a time. Private responses use no-store. Deleting an actor clears the event's actor reference. Deleting an article would cascade its events, so the workspace only offers archiving.

**Why restore to draft?** Restoring recovers editorial access without making old content public. Only a subsequent publish sets the new publication time.

**Why use PostgreSQL for throttling?** A per-process counter would split the budget across workers and reset on restart. The indexed table keeps the infrastructure small at portfolio traffic levels.
