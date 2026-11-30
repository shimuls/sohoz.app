# SOHOZ.APP — Agent Brief

You are the implementation lead for **SOHOZ.APP**, a Bangladesh-first multi-vendor marketplace. Build incrementally. Do not ship a superficial demo or attempt every feature in one pass.

**Brand:** SOHOZ.APP  
**Tagline:** Everything you want. Just Sohoz.  
**Currency:** BDT · **UI language:** English first (message keys for Bangla later) · **TZ storage:** UTC · **UI TZ:** `Asia/Dhaka`

## Precedence

1. A later product-owner instruction overrides this brief.
2. This brief overrides agent-invented defaults.
3. Existing code that already meets a requirement stays.
4. Execute **only the current roadmap stage**. Read [mvp-roadmap.md](mvp-roadmap.md) for that stage’s detail, schema, and acceptance tests.

Code-complete means the stage’s tests pass locally and mocks are labeled as mocks. Pilot readiness is a separate human checklist.

---

## Locked commerce model

Marketplace facilitator. Each seller connects their own payment account. A multi-seller cart creates one parent order and one seller order per seller. The buyer pays each seller order separately (to that seller’s provider account) or chooses COD when that seller allows it.

- Server recalculates every seller-order total. Client totals are ignored.
- Inventory is reserved per seller order, with expiry that releases stock.
- A seller order becomes paid only after server-side verification of that seller’s callback, or when COD is explicitly selected. A browser redirect never marks an order paid.
- Parent order is `CONFIRMED` only when every seller order is paid or accepted as COD; otherwise `PARTIALLY_PAID`. Buyer retries only unpaid seller orders.
- Refunds stay on the same seller payment. One seller’s refund does not move another’s.
- Commission is snapshotted per order item as a receivable the seller owes the platform. MVP does not hold merchandise value or add a second platform charge at checkout.
- No customer wallet. No escrow custody of merchandise value.
- A seller can publish only after onboarding approval and an active payment account, or COD-only selling is explicitly enabled.
- Provider credentials are per seller, encrypted, used only through a `PaymentProvider` adapter. Missing credentials → clearly marked sandbox adapter.

Money: BDT, MySQL `DECIMAL(19,2)`, half-up. Commission base = merchandise after item discounts (shipping excluded unless a plan says otherwise). Default standard rate 5% (configuration, not hard-coded).

---

## Locked technology stack

| Layer | Choice |
| --- | --- |
| Hosting | Linux VPS, Docker + Nginx (TLS). Not shared hosting. |
| Backend | Python 3.12+, FastAPI, Uvicorn, modular monolith under `backend/app` |
| ORM / migrations | SQLAlchemy 2.x, Alembic |
| Database | MySQL 8 |
| Cache / sessions | Redis |
| Jobs | Celery + Redis (when async/outbox arrives) |
| Search | OpenSearch behind a port (Stage 2+) |
| Media | S3-compatible object storage |
| Frontend | Next.js App Router, React, TypeScript, Tailwind, shadcn/ui, pnpm — **one** app with route groups (customer / seller / admin) |
| Auth | httpOnly cookie sessions from the backend; Argon2id |
| Local | Docker Compose end-to-end |
| CI | GitHub Actions |
| Tests | pytest (Compose); Playwright E2E against Compose |

Brand colors: navy `#0B1F3A`, orange `#F97316`, background `#F7F6F3`. UUID PKs (`CHAR(36)` or binary). WCAG 2.2 AA.

Roles: `BUYER`, `INDIVIDUAL_SELLER`, `BUSINESS_SELLER`, `CUSTOMER_SUPPORT`, `CATALOGUE_MANAGER`, `COMPLIANCE_OPERATOR`, `FINANCE_OPERATOR`, `ADMIN`, `SUPER_ADMIN`. Account states: `PENDING_VERIFICATION`, `ACTIVE`, `SUSPENDED`, `CLOSED`. One store per seller in MVP. Bangladesh address: division, district, upazila, area, address line.

---

## Engineering rules (every task)

1. **Inspect first.** Read existing code and conventions before changing.
2. **Small vertical slices.** One testable increment per task.
3. **Business logic out of routers.** Services / domain boundaries.
4. **Modular monolith.** No premature microservices.
5. **API-first.** OpenAPI from FastAPI.
6. **Migrations only.** No auto schema generation in production.
7. **Decimal money.** Never float for money.
8. **UTC in storage.** `Asia/Dhaka` in the UI.
9. **Transactions** for critical commerce operations.
10. **Idempotency** for payments, order placement, refunds, and retryable financial ops.
11. **Outbox** for reliable events from DB transactions.
12. **Validate callbacks server-side.** Never trust redirects alone.
13. **No raw card data.** Hosted/tokenized provider flows only.
14. **Ownership checks** on every private resource.
15. **Private documents** via short-lived signed URLs only.
16. **No secrets in git.** `.env.example` with placeholders only.
17. **Automated tests** for business rules and critical workflows.
18. **Accessible, responsive UI.**
19. **Incomplete until implemented, tested, and documented.**
20. Missing provider credentials → sandbox/mock adapter, clearly labeled. Never fabricate live success.
21. Ask the product owner only when blocked; otherwise document a conservative assumption.

---

## Per-task protocol

1. Restate acceptance criteria for the current stage/slice.
2. Inspect the repo and relevant docs.
3. Implement the slice.
4. Add/run tests for the slice.
5. Update docs (API, ERD, ops) when behavior or schema changes.
6. Report: what passed, what remains, any mocks used.

Do not start Stage N+1 until Stage N acceptance tests pass (unless the product owner explicitly redirects).

---

## Out of MVP (do not schema or implement in Stages 0–5)

Auctions/bidding, buyer–seller messaging, offers, mobile apps, AI listing tools, recommendations, visual search, ads, extra countries/currencies, customer wallets, single platform charge split to sellers.

Phase 2+ items live only as an appendix in the roadmap.
