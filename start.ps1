$ErrorActionPreference = "Stop"

Write-Host "1. Building and starting Gyanloop stack..." -ForegroundColor Cyan
docker compose up -d --build
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "2. Applying Alembic migrations..." -ForegroundColor Cyan
docker compose exec backend alembic upgrade head
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "3. Seeding initial data..." -ForegroundColor Cyan
docker compose exec backend python -m app.seed
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "4. Running backend test suite..." -ForegroundColor Cyan
docker compose exec backend pytest -v
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "Gyanloop is up: http://localhost:5173 (API: http://localhost:8000/docs)" -ForegroundColor Green
