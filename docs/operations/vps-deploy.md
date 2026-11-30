# VPS deploy shape (Stage 0)

Production mirrors local Compose: API, web, MySQL, Redis on a Linux VPS, fronted by Nginx with TLS. Not shared hosting.

## Outline

1. Provision a VPS (Namecheap or equivalent) with Docker Engine + Compose plugin.
2. Point DNS A/AAAA records for the domain at the VPS.
3. Clone the repo; copy `.env.example` to `.env` and set strong secrets.
4. `docker compose up -d --build` (production images may later drop `--reload`; Stage 0 documents the shape).
5. Install Nginx; use `infra/nginx/sohoz.conf` as a starting point.
6. Obtain certificates (e.g. Certbot) and enable the TLS `server` block.
7. Restrict MySQL/Redis to the Docker network; do not publish DB ports publicly in production.

## Rollback

- Keep prior Compose image tags or git tags.
- Restore MySQL from the latest backup before rolling forward again.
- Nginx config changes: keep a previous conf and `nginx -t` before reload.

Backup restore, UAT, and pilot sign-off remain a human checklist (Stage 5).
