# Verification

## Delivery status

Python source syntax, YAML parsing, shell syntax, template route/file references and ZIP integrity are statically checked. Django and PostgreSQL are not installed in the authoring environment and downloading Python packages failed because external package-network access was unavailable. Docker is also unavailable. Consequently the Django runtime, migrations, PostgreSQL tests, rendering, Docker build and actual cloud deployment have not been executed here. This is deployment-configured source, not a verified live service. Run the following checks before sharing with recruiters.

## Automated checks

`docker compose exec web python manage.py test --verbosity 2` runs 11 test methods covering public visibility, HTML escaping, search, pagination, anonymous/reader rejection, author ownership, forged fields, publication permissions, full lifecycle and audit, category protection, validation, CSRF, logout, admin access, health and login. CI runs them against PostgreSQL. The test runner reports the real result after dependencies are installed.

## Manual acceptance checklist (not yet executed)

- [ ] Docker build succeeds, PostgreSQL healthy, startup migrations succeed.
- [ ] `python manage.py check` and `makemigrations --check --dry-run` pass.
- [ ] PostgreSQL test suite passes.
- [ ] Seed command runs twice without duplicates; seven public and two nonpublic samples.
- [ ] Home and article pages render with CSS at desktop and mobile widths.
- [ ] Search for “database”, filter category, navigate to second page, clear filters.
- [ ] Login with administrator; create category and Author/Editor accounts.
- [ ] Author creates/edits own draft; invalid/blank form shows errors.
- [ ] Another author cannot preview or edit it; Author cannot publish.
- [ ] Editor publishes draft; public page is visible in an incognito browser.
- [ ] Editor archives; public URL returns 404; restore returns to draft; publish again.
- [ ] Category in use cannot be deleted; empty category can be deleted.
- [ ] Audit events record actor and action. Logout works only via POST.
- [ ] Stop/restart containers; articles remain in PostgreSQL.
- [ ] GitHub Actions passes on a clean clone; deploy to hosting; repeat smoke tests.
- [ ] Production HTTPS, secure cookies, `check --deploy`, health check and static assets verified.

Security notes: authentication is Django session-based; CSRF and output escaping are built in. This baseline does not add brute-force rate limiting, MFA, rich-text sanitization, public media uploads, user signup or public writable demo accounts. Use provider/edge rate limiting and MFA for real-world admin access as appropriate; do not treat this as audited production software.
