# SOHOZ.APP

Bangladesh-first multi-vendor marketplace. Tagline: **Everything you want. Just Sohoz.**

## Stack (locked)

| Layer | Choice |
| --- | --- |
| API | Python 3.12+, FastAPI (`backend/app`) |
| Web | Next.js App Router (`apps/web`) |
| DB / cache | MySQL 8, Redis |
| Local runtime | Docker Compose |

Product brief: [docs/product/SOHOZ_CODEX_MASTER_PROMPT.md](docs/product/SOHOZ_CODEX_MASTER_PROMPT.md)  
Roadmap: [docs/product/mvp-roadmap.md](docs/product/mvp-roadmap.md)

## Prerequisites

- Docker Desktop (Compose v2)
- Optional for host-side work: Node 22+, pnpm 9, Python 3.12+

## Quick start

```bash
cp .env.example .env
docker compose up --build
```

| Service | URL |
| --- | --- |
| Web | http://localhost:3000 |
| API | http://localhost:8000 |
| OpenAPI | http://localhost:8000/docs |
| Health | http://localhost:8000/health |

Hot reload: `backend/app` and `apps/web` are bind-mounted.

## Smoke test

With the stack running:

```bash
docker compose exec api pytest -q
./scripts/smoke.sh
```

On Windows PowerShell without bash:

```powershell
.\scripts\smoke.ps1
```

## Demo data

Populate categories, brands, sellers, and published listings (idempotent):

```powershell
.\scripts\seed-demo.ps1
```

```bash
./scripts/seed-demo.sh
```

Demo sellers use password `DemoSeller1!` (emails like `demo.gadgets@sohoz.local`).

## Current stage

**Stage 2 — Catalogue, listings, inventory, search.**

Stage 1 remains available (auth, seller onboarding, admin review).

- Categories, brands, attributes, commission plans (default 5%)
- Seller listings with draft → moderation → publish lifecycle
- Inventory movements; listing media with content sniffing
- Search port: `SEARCH_BACKEND=memory` (**labeled MOCK**) or `opensearch`
  - Optional: `docker compose --profile opensearch up` then set `SEARCH_BACKEND=opensearch`
- Bootstrap admin: `BOOTSTRAP_ADMIN_EMAIL` / `BOOTSTRAP_ADMIN_PASSWORD`

Web routes: `/browse`, `/listings/[id]`, `/seller/listings`, plus Stage 1 auth routes

## Production shape

VPS runs the same Compose services behind Nginx TLS. See [docs/operations/vps-deploy.md](docs/operations/vps-deploy.md) and [infra/nginx/sohoz.conf](infra/nginx/sohoz.conf).
