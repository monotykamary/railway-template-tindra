# Tindra on Railway

> **Unpublished 1.6.0 candidate — DEFER.** PostgreSQL shared-memory compatibility
> and all runtime gates remain unproved. See [MIGRATION.md](MIGRATION.md).
> The deploy button targets the existing published template, not this branch.

A pinned Railway deployment for [Tindra](https://github.com/blendbyte/tindra), the self-hosted error tracking, performance monitoring, uptime monitoring, and cron monitoring platform that is compatible with every Sentry SDK.

One Go binary, one PostgreSQL database. Point your existing Sentry SDK DSN at Tindra and nothing else changes.

[![Deploy on Railway](https://railway.com/button.svg)](https://railway.com/deploy/tindra?referralCode=ZqgrJ0)

## What this deploys

- Candidate Tindra `1.6.0` (pinned: [release v1.6.0](https://github.com/blendbyte/tindra/releases/tag/v1.6.0), image `ghcr.io/blendbyte/tindra:1.6.0`, digest `sha256:9a8baa3fd6d93ebf6b46361b96261d1910e8d1687f987f487c53da9ec1d8f8c2`)
- Unchanged PostgreSQL `18.6-alpine` with a persistent volume; exact published digest in `versions.env`
- A `tindra-setup` one-shot service that creates the first administrator
- A Railway volume on the Tindra service for uploaded source maps (`/data`)

All background jobs — uptime probes, cron monitor evaluation, alert digests, retention, and version checks — run inside the single Tindra process. No Redis, no worker service, no queue.

## First administrator

Tindra has no sign-up page. The template ships a `tindra-setup` service (see [`setup/`](setup)) that runs the official Tindra CLI once against the database and creates the first administrator, then stops. Set `SETUP_ADMIN_EMAIL` and `SETUP_ADMIN_PASSWORD` (minimum 12 characters) on the `tindra-setup` service — the template prompts for them at deploy time. If the administrator already exists, the service exits successfully with "nothing to do"; delete the service after your first login.

On first login you will be asked to set up MFA (this is the default `REQUIRE_MFA=true`).

## Important limits

- Tindra is licensed under the [Elastic License 2.0](https://www.elastic.co/licensing/elastic-license): you may self-host it freely, but you may not offer it to third parties as a hosted or managed service, and you must preserve upstream notices. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
- Source maps are stored on the Tindra service volume. Do not remove the volume; stack-trace resolution depends on it.
- Email alerts require an external provider (SMTP, Postmark, Brevo, Lettermint, AhaSend, or Cloudflare Email Routing) — leave `EMAIL_PROVIDER` unset to run without email.
- SSO (Google, GitHub, Microsoft, Auth0, Zitadel, generic OIDC) requires provider credentials and `OAUTH_REDIRECT_BASE`.
- Tindra contacts `tindra.sh` every 6 hours to check for new versions. Disable with `DISABLE_VERSION_CHECK=true`.
- The main `tindra` service runs the official upstream image unmodified. The only repository-owned adapter is the `tindra-setup` bootstrap image ([`setup/`](setup)), which adds a shell runtime around the pinned upstream CLI because the upstream image is distroless.

## Version pins

See [`versions.env`](versions.env). Every image is pinned by version and immutable registry digest; no service uses `latest`.

## Updating

1. Back up PostgreSQL and the Tindra `/data` volume.
2. Review upstream [release notes](https://github.com/blendbyte/tindra/releases) for migration or behavior changes.
3. Update the image tag and digest in the template deliberately.
4. Validate ingest, uptime probing, cron check-ins, alerts, and logs on a disposable Railway project before cutting over.

## Upstream and license

- Source: https://github.com/blendbyte/tindra
- Docs: https://tindra.sh/docs
- Release: https://github.com/blendbyte/tindra/releases/tag/v1.6.0
- License: Elastic License 2.0; see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE)
