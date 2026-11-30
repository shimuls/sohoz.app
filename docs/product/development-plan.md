# SOHOZ.APP development plan

This task writes the plan documents only. It does not scaffold the application.

The current file, [SOHOZ_CODEX_MASTER_PROMPT.md](SOHOZ_CODEX_MASTER_PROMPT.md), stays the entry prompt and becomes a short agent brief. The build sequence moves to [mvp-roadmap.md](mvp-roadmap.md). Valid domain rules from the current prompt (roles, listing lifecycle, critical tests, engineering constraints) are kept. Open choices that would make an agent invent architecture are closed with the defaults below.

## Locked commerce model

The platform is a marketplace facilitator. Each seller connects their own payment account. A multi-seller cart creates one parent order and one seller order per seller. The buyer pays each seller order separately, to that seller's provider account, or chooses cash on delivery when that seller allows it.

```mermaid
flowchart LR
  cart[Cart] --> checkout[Checkout]
  checkout --> parent[ParentOrder]
  parent --> sellerOrderA[SellerOrderA]
  parent --> sellerOrderB[SellerOrderB]
  sellerOrderA --> payA[SellerAPaymentAccount]
  sellerOrderB --> payB[SellerBPaymentAccount]
```

Rules the roadmap will state:

- Server recalculates every seller-order total. Client totals are ignored.
- Inventory is reserved per seller order, with an expiry that releases stock.
- A seller order becomes paid only after server-side verification of that seller's callback, or when COD is explicitly selected. A browser redirect never marks an order paid.
- The parent order is `CONFIRMED` only when every seller order is paid or accepted as COD. Otherwise it stays `PARTIALLY_PAID`, and the buyer can retry only the unpaid seller orders.
- Refunds are issued on the same seller payment. One seller's refund does not move another seller's payment.
- Commission is snapshotted per order item and recorded as a receivable the seller owes the platform. The MVP does not deduct it from a platform-held balance, and it does not add a second platform charge at checkout.
- No customer wallet and no escrow custody of merchandise value.
- A seller can publish only after onboarding is approved and they have an active payment account, or COD-only selling is explicitly enabled for them.
- Provider credentials are stored per seller, encrypted, and used only through a `PaymentProvider` adapter. Missing credentials use a clearly marked sandbox adapter.

Money: BDT, MySQL `DECIMAL(19,2)`, half-up rounding. Commission base is merchandise value after item discounts. Shipping is excluded from commission unless a plan says otherwise. Seed rates are configuration, with a default standard rate of 5 percent.

## Technology stack

| Layer | Choice |
| --- | --- |
| Hosting | Linux VPS (Namecheap VPS or equivalent). Domain/DNS may stay on Namecheap. Not shared hosting. |
| Backend | Python 3.12+, FastAPI, Uvicorn, modular monolith under `backend/app` |
| ORM / migrations | SQLAlchemy 2.x, Alembic |
| Primary database | MySQL 8 |
| Cache / sessions | Redis |
| Background jobs | Celery + Redis (or RabbitMQ later if needed for outbox fan-out) |
| Search | OpenSearch behind a search port (Stage 2+) |
| Media | S3-compatible object storage |
| API docs | OpenAPI from FastAPI |
| Frontend | Next.js App Router, React, TypeScript, Tailwind, shadcn/ui, pnpm |
| Auth | httpOnly cookie sessions from the backend; Argon2id password hashing |
| Local / deploy | Full local/dev stack runs in Docker Compose (API, web, MySQL, Redis, and later Celery/OpenSearch). Production on the VPS also runs in Docker behind Nginx (TLS). |
| CI | GitHub Actions |
| Tests | pytest inside Compose (or against Compose services); Playwright for E2E against the Compose stack |

## Other defaults the brief will lock

- One Next.js app with route groups for customer, seller, and admin. Brand colors: navy `#0B1F3A`, orange `#F97316`, neutral background `#F7F6F3`.
- English UI first, with all user-facing copy in message keys so Bangla can be added later.
- Tokens are not stored in `localStorage`.
- One store per seller in the MVP. Sellers create their own listings. An admin-defined shared product is optional and only for new goods. Used goods are unique listings.
- Bangladesh addresses use division, district, upazila, area, and address line.
- Development environment is Docker Compose end-to-end. Stage 0 services: FastAPI, Next.js, MySQL, Redis. Celery workers join when async jobs/outbox arrive; OpenSearch joins with search. Hot-reload bind mounts for backend and frontend. UUID primary keys (stored as `CHAR(36)` or binary UUID). UTC in storage, `Asia/Dhaka` in the UI.
- WCAG 2.2 AA for customer, seller, and admin screens.
- Precedence: a later product-owner instruction overrides the brief; the brief overrides agent-invented defaults; existing code that already meets a requirement stays.

## Document split

[SOHOZ_CODEX_MASTER_PROMPT.md](SOHOZ_CODEX_MASTER_PROMPT.md) becomes the agent brief, roughly 250 to 350 lines:

- Role, precedence, and the locked decisions above.
- Engineering rules that must survive every task: inspect first, small vertical slices, decimal money, idempotency, outbox, ownership checks, private documents via short-lived signed URLs, no secrets in git, no feature called complete until implemented, tested, and documented.
- Per-task protocol: restate acceptance criteria, inspect, implement, test, update docs, report what passed and what remains.
- Instruction to execute only the current roadmap stage, and to read [mvp-roadmap.md](mvp-roadmap.md) for that stage's detail.
- Code-complete means the stage's tests pass locally and mocks are labeled as mocks. Pilot readiness stays a separate human checklist.

[mvp-roadmap.md](mvp-roadmap.md) holds the build sequence, state machines, schema scope per stage, and acceptance tests. Phase 2 auctions, Phase 3 AI, and Phase 4 international expansion stay listed as later work and are excluded from MVP schema and Stage 0.

## MVP roadmap

### Stage 0 — Foundation

Inspect the repo, record ADRs for the defaults above, add `README.md`, `.env.example`, and a Docker Compose dev stack that runs FastAPI, Next.js, MySQL, and Redis with health checks and hot reload. Add one smoke test runnable via Compose. Document the matching VPS deploy shape (Docker + Nginx reverse proxy). The first ERD covers only the tables Stage 1 needs.

### Stage 1 — Identity and seller onboarding

Registration with email or mobile OTP, login and logout, password reset, profile, addresses, RBAC, account states (`PENDING_VERIFICATION`, `ACTIVE`, `SUSPENDED`, `CLOSED`). Roles: `BUYER`, `INDIVIDUAL_SELLER`, `BUSINESS_SELLER`, `CUSTOMER_SUPPORT`, `CATALOGUE_MANAGER`, `COMPLIANCE_OPERATOR`, `FINANCE_OPERATOR`, `ADMIN`, `SUPER_ADMIN`. Individual and business seller applications, private document storage, admin review (`PENDING`, `UNDER_REVIEW`, `APPROVED`, `REJECTED`, `SUSPENDED`), one store, and seller payment-account registration.

### Stage 2 — Catalogue, listings, inventory, search

Categories, brands, category attributes, commission plan configuration, listings for new and used goods, media validation, moderation (`DRAFT` to `PUBLISHED`, plus `REJECTED`, `PAUSED`, `SOLD_OUT`, `EXPIRED`, `ARCHIVED`), inventory movements, and OpenSearch behind a search port. Only published, approved, available listings are indexed. MySQL remains authoritative.

### Stage 3 — Cart, checkout, and per-seller payment

Cart across sellers. Checkout revalidates price, stock, and seller eligibility, then writes immutable snapshots. Parent order plus seller orders. Reservation expiry. Idempotency keys on placement and on each payment callback.

Parent states: `PENDING_PAYMENT`, `PARTIALLY_PAID`, `CONFIRMED`, `CANCELLED`.

Seller-order states: `PENDING_PAYMENT`, `PAYMENT_FAILED`, `COD_PENDING`, `CONFIRMED`, `PROCESSING`, `READY_TO_SHIP`, `SHIPPED`, `DELIVERED`, `COMPLETED`, plus `CANCELLED`, return, and refund states. Transitions are explicit and audited. Clients cannot set arbitrary statuses.

Payment and courier work uses adapter interfaces. COD and a sandbox payment adapter are the first implementations. A named live provider (SSLCOMMERZ, bKash, or Nagad) and a named courier (Pathao, Steadfast, or RedX) are added only after that seller's credentials and a sandbox test exist.

### Stage 4 — Commission receivables, refunds, reviews, admin

Append-only ledger entries for commission receivables and refund adjustments. Corrections are reversals. Settlement batches in the MVP are receivable statements for sellers, not platform payouts of merchandise value. Verified reviews from eligible buyers. Permission-checked admin for users, seller review, catalogue, listings, orders, refunds, commission plans, and audit logs. Promotions, support tickets, and a notification product wait until after this stage unless a later instruction pulls them in.

### Stage 5 — Hardening and VPS pilot

The twelve critical tests adapted to per-seller payment: concurrent last unit, duplicate callbacks, failed payment retry, correct seller-order split, seller and buyer isolation, price change at checkout, reservation expiry, commission and refund reconciliation, duplicate courier webhooks, suspended seller, and admin permission checks. Security and load tests are specified. Deploy to the VPS with TLS, backups, and rollback docs. Backup restore, UAT, and pilot sign-off are a human checklist, separate from code-complete.

## Out of MVP

Auctions and bidding, buyer-seller messaging, offers, mobile apps, AI listing tools, recommendations, visual search, ads, additional countries and currencies, customer wallets, and a single platform charge that is later split to sellers.

## Document status

1. `SOHOZ_CODEX_MASTER_PROMPT.md` rewritten as the short agent brief (Python/FastAPI, MySQL, VPS, seller-owned payments).
2. `mvp-roadmap.md` added with stages 0–5 and later-phase appendix.

**Next implementation stage:** Stage 3 — Cart, checkout, and per-seller payment (after Stage 2 acceptance).
