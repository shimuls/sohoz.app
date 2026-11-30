#!/usr/bin/env sh
set -eu
echo "Seeding demo catalogue data..."
docker compose exec api python -m app.demo.seed
echo "Done. Browse http://localhost:3000/browse"
echo "Demo seller password: DemoSeller1!"
