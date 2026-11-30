# ADR 0001: Technology stack

## Status

Accepted

## Context

SOHOZ.APP needs a marketplace MVP on a single VPS with a clear local Docker workflow. Earlier drafts mentioned Java/Spring and PostgreSQL; product direction locked a Python/FastAPI and MySQL stack.

## Decision

- Backend: Python 3.12+, FastAPI, Uvicorn, SQLAlchemy 2.x, Alembic
- Database: MySQL 8
- Cache/sessions: Redis
- Frontend: Next.js App Router, TypeScript, Tailwind, shadcn/ui, pnpm
- Auth: httpOnly cookie sessions; Argon2id
- Local and production runtime: Docker Compose; production fronted by Nginx with TLS
- Jobs/search: Celery and OpenSearch added when Stage needs them (not Stage 0)

## Consequences

- One language for API services and scripts; strong OpenAPI generation from FastAPI
- MySQL `DECIMAL(19,2)` for BDT money
- Agents must not reintroduce Spring/PostgreSQL/Flyway unless the product owner changes this ADR
