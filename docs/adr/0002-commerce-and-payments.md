# ADR 0002: Commerce and per-seller payments

## Status

Accepted

## Context

Multi-seller checkout must not imply platform custody of merchandise funds. Bangladesh sellers commonly use local PSPs and COD.

## Decision

- Platform is a marketplace facilitator, not a merchant-of-record for merchandise value
- One parent order; one seller order per seller; buyer pays each seller order separately (or COD)
- Server-side totals only; inventory reservation with expiry; payment marked paid only after verified callback or explicit COD
- Commission is a snapshotted receivable owed by the seller to the platform
- `PaymentProvider` / `CourierProvider` adapters; sandbox when live credentials are absent

## Consequences

- Parent order can be `PARTIALLY_PAID`
- Refunds and ledger entries stay seller-scoped
- No customer wallet or escrow tables in MVP
