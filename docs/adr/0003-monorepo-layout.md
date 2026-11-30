# ADR 0003: Monorepo layout

## Status

Accepted

## Context

Customer, seller, and admin UIs share design tokens and API contracts. A modular monolith avoids premature service splits.

## Decision

```text
sohoz.app/
  apps/web/           # Next.js — route groups (customer), (seller), (admin)
  backend/app/        # FastAPI modular monolith
  infra/docker/       # Dockerfiles
  infra/nginx/        # Production reverse proxy sample
  docs/               # product, adr, architecture, database, operations
  docker-compose.yml
  .env.example
  README.md
```

One Next.js app (not separate seller/admin apps) for MVP. Backend packages by domain under `backend/app`.

## Consequences

- Shared UI and cookies across surfaces
- Domain modules grow inside the monolith until a concrete split reason appears
