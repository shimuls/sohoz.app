# SOHOZ.APP — MVP roadmap

Execute one stage at a time. Acceptance tests must pass before claiming the stage complete. See [SOHOZ_CODEX_MASTER_PROMPT.md](SOHOZ_CODEX_MASTER_PROMPT.md) for locked decisions.

## Stage 0 — Foundation

**Goal:** Runnable local stack and documented deploy shape. No product features yet.

### Deliverables

- ADRs for stack, commerce model, monorepo layout
- `README.md`, `.env.example`
- Docker Compose: FastAPI, Next.js, MySQL 8, Redis — health checks, hot-reload bind mounts
- Smoke test runnable via Compose (`GET /health` + web reachability)
- VPS deploy notes (Docker + Nginx TLS)
- ERD covering only tables Stage 1 needs (draft)

### Acceptance

- [x] `docker compose up` brings API, web, MySQL, Redis to healthy
- [x] Smoke test passes
- [x] README documents how to run locally and where VPS notes live
- [x] No Stage 1+ feature code required beyond placeholders

### Schema (Stage 0)

None required beyond empty/migration baseline. Stage 1 ERD is documentary only until Stage 1 implements migrations.

---

## Stage 1 — Identity and seller onboarding

Registration (email or mobile OTP), login/logout, password reset, profile, addresses, RBAC, account states. Seller applications (individual/business), private documents, admin review, one store, seller payment-account registration.

### Key states

- Account: `PENDING_VERIFICATION` → `ACTIVE` | `SUSPENDED` | `CLOSED`
- Seller application: `PENDING` → `UNDER_REVIEW` → `APPROVED` | `REJECTED` → `SUSPENDED`

### Acceptance (summary)

- [x] Auth via httpOnly cookies; Argon2id passwords; OTP adapter with impossible-in-production dev adapter
- [x] Ownership and permission checks; admin can approve/reject sellers
- [x] Payment account registered (sandbox ok if credentials missing)
- [x] Stage 1 pytest suite passes in Compose

---

## Stage 2 — Catalogue, listings, inventory, search

Categories, brands, attributes, commission plans, listings (new/used), media validation, moderation lifecycle, inventory movements, OpenSearch behind a search port. MySQL authoritative; index only published/approved/available.

### Listing states

`DRAFT` → `SUBMITTED` → `UNDER_MODERATION` → `PUBLISHED` (+ `REJECTED`, `PAUSED`, `SOLD_OUT`, `EXPIRED`, `ARCHIVED`)

### Acceptance

- [x] Categories, brands, category attributes, commission plans (default 5%)
- [x] Seller listings (new/used) with media validation and inventory movements
- [x] Explicit moderation transitions; sellers cannot self-publish
- [x] Search port indexes only published + available; MySQL authoritative
- [x] `SEARCH_BACKEND=memory` is a labeled MOCK; OpenSearch via compose profile `opensearch`
- [x] Stage 2 pytest passes in Compose

---

## Stage 3 — Cart, checkout, per-seller payment

Multi-seller cart; checkout revalidation; parent + seller orders; reservation expiry; idempotency on placement and payment callbacks. COD + sandbox payment adapters first.

### Parent order states

`PENDING_PAYMENT` → `PARTIALLY_PAID` → `CONFIRMED` | `CANCELLED`

### Seller order states

`PENDING_PAYMENT`, `PAYMENT_FAILED`, `COD_PENDING`, `CONFIRMED`, `PROCESSING`, `READY_TO_SHIP`, `SHIPPED`, `DELIVERED`, `COMPLETED`, plus cancel/return/refund states. Explicit audited transitions only.

---

## Stage 4 — Commission receivables, refunds, reviews, admin

Append-only ledger for commission receivables and refund adjustments (corrections = reversals). Settlement batches = receivable statements, not merchandise payouts. Verified reviews. Permission-checked admin surfaces.

---

## Stage 5 — Hardening and VPS pilot

Twelve critical tests (concurrent last unit, duplicate callbacks, failed payment retry, seller-order split, isolation, price change at checkout, reservation expiry, commission/refund reconciliation, duplicate courier webhooks, suspended seller, admin permissions). Security/load specs. VPS deploy with TLS, backups, rollback. Backup restore / UAT / pilot sign-off = human checklist.

---

## Later phases (excluded from MVP schema)

| Phase | Scope |
| --- | --- |
| Phase 2 | Auctions and bidding |
| Phase 3 | AI listing tools, recommendations, visual search |
| Phase 4 | International expansion, extra currencies |

Also deferred: messaging, offers, mobile apps, ads, wallets, single platform charge.
