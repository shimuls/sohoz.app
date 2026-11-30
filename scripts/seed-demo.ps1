$ErrorActionPreference = "Stop"
Write-Host "Seeding demo catalogue data..."
docker compose exec api python -m app.demo.seed
Write-Host "Done. Browse http://localhost:3000/browse"
Write-Host "Demo seller password: DemoSeller1!"
