# Tindra 1.1.3 → 1.6.0 candidate — NOT RELEASED

**DEFER:** upstream `v1.6.0` explicitly requires PostgreSQL `shm_size: 1g`
for parallel queries. Railway does not expose this setting. No source-supported
substitute has been established. Boot success would not resolve this gap.
Do not promote this branch or describe it as Railway-validated.

## Pins and provenance

App and setup CLI: `ghcr.io/blendbyte/tindra:1.6.0@sha256:9a8baa3fd6d93ebf6b46361b96261d1910e8d1687f987f487c53da9ec1d8f8c2`.
Upstream tag object `503e1c3432a93a64d69aa75404dabfb639324150` resolves to
`46abe62c02d37be15cbd4b7893ba853be32959b8`; tag is unsigned and the OCI
revision label matches the commit. Linux amd64 is present in the index.

Preserve the published database **exactly**:
`postgres:18.6-alpine@sha256:6c538e7206ea40ff740ef27883529390a690b6ead6ba96b44c67a9f7c638e8fd`.
Today's tag resolves to a different digest; this is not permission to change it.
Published setup source floats. Independently resolved wrapper HEAD on 2026-11-16:
`05cc8b8eecbbdd565cb993bb2176cfae298eb3d4`, whose setup Dockerfile matches the
published 1.1.3 app digest. This is a reproducible current snapshot, **not**
proof of historical deployments' commits.

## Migration and rollback

Back up PostgreSQL and the app `/data` volume (source maps). Review every
intervening release. The app applies schema migrations on startup. In 1.6.0,
`0039_web_push` and `0040_push_failing_since` add tables/indexes. The VAPID
private key persists in `instance_secrets`; database backups must retain it.
Browser push requires HTTPS and outbound access to browser-vendor push services.
Keep `COOKIE_SECURE=true`, `REQUIRE_MFA=true` and HTTPS `PUBLIC_URL` unchanged.
Do not downgrade a migrated database without upstream compatibility evidence;
restore the database and matching `/data` backup together to roll back.

## Unexecuted product fixture

`scripts/smoke.py` is source-reviewed but **not runtime-tested**. It authenticates
a disposable account, enrolls MFA, creates and updates a retained project, and
creates/deletes a separate temporary project. Original session, account ID and
content, project ID and content must survive upgrade and exact redeploy. Only
`SMOKE_PHASE=boot` can seed. Invalid-password and unauthenticated requests must
fail. Requires verified HTTPS `BASE_URL`, `TINDRA_EMAIL`, `TINDRA_PASSWORD`, and
`TINDRA_STATE_FILE` in a private directory **outside exported evidence**. For
an owned loopback TLS fixture, `SSL_CERT_FILE` may name its explicitly trusted CA.
Never disable certificate verification or change production cookie settings.
The state contains a session and project key; delete it with the owned stack.

Not covered: ingest/event identity, source-map bytes, uptime/cron execution,
browser push, timed soaks, migrations, native logs, cleanup, scheduler closure.
Those independent gates remain required. No runtime jobs have been admitted
while the platform prerequisite is unresolved. No Railway mutations/publication.
