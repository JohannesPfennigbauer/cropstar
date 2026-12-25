# Cropstar

Open-source farm management for regenerative agriculture — built around learning by doing.

Cropstar does not decide for the farmer. It supplies context, background and consequences
so the farmer can make an informed decision. Every number it shows carries an uncertainty
band, a source, and an answer to "why?".

> **Status: Stage 3 in progress.** Landing page and blog in German (default) and English.
> The farm app has started: an API with a PostGIS database, reachable from the web app. The
> simulation model and the data pipeline do not exist yet. See
> [`.github/instructions/general.instructions.md`](.github/instructions/general.instructions.md)
> for the full project charter and the staged plan, [`CONTEXT.md`](CONTEXT.md) for the
> domain vocabulary and [`docs/adr/`](docs/adr) for architecture decisions.

## Repository layout

```
apps/web/             Nuxt 4 app — landing page, blog and the farm app under /app
apps/api/             FastAPI service with PostgreSQL + PostGIS (Python, uv workspace member)
packages/api-client/  Typed TypeScript client, generated from the API's OpenAPI schema
content/              Markdown blog posts
docker/               Production images, full-stack compose and the development database
```

The browser only ever talks to the web origin: the Nuxt server proxies `/api/**` to the
API, so there is no CORS and a self-hosted instance needs one domain. Directories for the
model and the shared contracts are added when the stage that needs them starts.

## Configuration

All of these are optional in development and set as environment variables in production.

Web app:

| Variable | Purpose |
| --- | --- |
| `NUXT_API_BASE_URL` | Where the `/api` proxy forwards to (default `http://localhost:8000`) |
| `NUXT_PUBLIC_CONTACT_EMAIL` | Address behind the contact and early-access buttons |
| `NUXT_PUBLIC_REPOSITORY_URL` | Repository linked from the header and footer |
| `NUXT_PUBLIC_I18N_BASE_URL` | Public origin, required for correct `hreflang` and canonical links |

API:

| Variable | Purpose |
| --- | --- |
| `CROPSTAR_ENVIRONMENT` | `development` unlocks demo data (`cropstar-api seed-demo`); default `production` |
| `CROPSTAR_DATABASE_URL` | URL of the PostGIS database; `postgres://…` as shown by Coolify works as-is |
| `CROPSTAR_HOST`, `CROPSTAR_PORT` | Bind address of the API server (default `0.0.0.0:8000`) |
| `CROPSTAR_PUBLIC_BASE_URL` | Origin users reach Cropstar under, for links in emails (default `http://localhost:3000`) |
| `CROPSTAR_REGISTRATION_OPEN` | `false` lets only invited people in (default `true`) |
| `CROPSTAR_SESSION_LIFETIME_DAYS` | How long a sign-in lasts (default `30`) |
| `CROPSTAR_COOKIE_SECURE` | Send the session cookie over HTTPS only (default `true`; browsers accept it on `http://localhost`) |
| `CROPSTAR_SMTP_HOST`, `CROPSTAR_SMTP_PORT`, `CROPSTAR_SMTP_USERNAME`, `CROPSTAR_SMTP_PASSWORD`, `CROPSTAR_SMTP_FROM`, `CROPSTAR_SMTP_STARTTLS` | Optional email for password reset. Without a host, the Instance Operator resets passwords with `cropstar-api reset-password <email>` |
| `CROPSTAR_TEST_DATABASE_URL` | Server the API tests create their throwaway database on |
| `CROPSTAR_E2E_DATABASE_URL` | Database the browser tests run against (default: the development database) |

The full-stack compose file additionally reads `CROPSTAR_DB_PASSWORD` and
`CROPSTAR_WEB_PORT`.

## Prerequisites

- Node.js >= 22 and pnpm 10 (`corepack enable`)
- [`uv`](https://docs.astral.sh/uv/) — installs Python 3.12 and the API's dependencies
- [`just`](https://github.com/casey/just) (optional — every recipe is a plain pnpm or uv command)
- Docker, for the development database and the production images

## Development

```bash
just install       # pnpm install + uv sync
just up            # database, migrations, API and web together; Ctrl+C stops API and web
just seed          # demo Farm with real INVEKOS plots; demo@cropstar.local / cropstar-demo
just quick         # while developing: lint, types, web unit tests (about 20 s)
just check         # before a commit: lint, typecheck, test, API client check, build — same as CI
```

`just up` serves the web app on http://localhost:3000 (the farm app lives under /app) and the
API on http://localhost:8000 (docs at /api/docs). `just db-up`, `just api-dev` and `just dev`
start the parts on their own.

While developing, run `just quick` plus the API tests you touched
(`uv run pytest apps/api/tests/test_tasks_api.py`) and the browser test of the feature
(`just e2e tasks`). Before committing, run `just check` and `just e2e`.

`just e2e` builds the web app and runs the Playwright browser tests against it, a real API
and the development database (they create throwaway users there). Install the browser once
with `pnpm --filter @cropstar/web exec playwright install --with-deps chromium`.

`/app` is the farm app behind sign-in; `/app/status` shows whether the API and database are
reachable. Without email configured, reset a password with `just reset-password <email>`, or
in a container with `cropstar-api reset-password <email>`.

After changing the API, regenerate the typed client and commit it with the change:
`just generate-api-client`. CI fails when the committed client is stale.

The demo data is a real Field pair from the public dataset "INVEKOS Feldstücke/Schläge
2026-1" (Agrarmarkt Austria, CC BY 4.0); field numbers and names are invented. The map uses
[basemap.at](https://basemap.at) orthophoto and map tiles.

Database migrations live in the API package (Alembic). Create one from `apps/api` with
`uv run alembic revision -m "…" --rev-id 0004`; the API applies pending migrations when it
starts.

## Container

Two images: `cropstar-web` (Node server, port `3000`, health probe `/healthz`) and
`cropstar-api` (port `8000`, health probe `/api/healthz`). The API migrates the database
when it starts, so run a single API replica. Neither image contains a reverse proxy or
terminates TLS — that is the job of whatever fronts them (Coolify's Traefik, in our
deployment).

`docker/compose.yaml` runs the whole stack — web, API and PostGIS — from a clean checkout.
Only the web app is published; the API and the database stay on the internal network.

```bash
just docker-up       # http://localhost:3000
just docker-health
```

## Deployment

GitHub Actions builds both images on every push to `main` and publishes them to
`ghcr.io/johannespfennigbauer/cropstar-web` and `ghcr.io/johannespfennigbauer/cropstar-api`.
Coolify deploys those prebuilt tags. The application server never builds.

First-time Coolify setup — image visibility, the PostGIS database, the API and web
applications, and the deploy webhook — is
scripted as an interactive walkthrough: `scripts/coolify-api-setup.sh`. The API reaches the
database through Coolify's internal network; the web app reaches the API through the
network alias `cropstar-api`. Database dumps are made by the operator's own `pg_dump` job.

## Licence

AGPL-3.0-only. The simulation model and the contracts will be published under a permissive
licence when they are added, so that researchers can adopt and cite them.
