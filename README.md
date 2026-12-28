# Gyanloop

**Where teaching and learning stay connected.**

## Phase 1 Setup (Docker Compose)

1. Copy `.env.example` to `.env` if customizing values:
   ```bash
   cp .env.example .env
   ```
2. Start PostgreSQL, Mailpit, FastAPI backend (runs Alembic migrations + seed script automatically), and React frontend:
   ```bash
   docker compose up --build
   ```
3. Open the app:
   - Frontend: `http://localhost:5173`
   - API Docs (Swagger): `http://localhost:8000/docs`
   - Mailpit (Dev Email): `http://localhost:8025`

## Seeded Demo Accounts

| Role | Email | Password |
|---|---|---|
| Admin | `admin@gyanloop.edu` | `Admin@123` |
| Teacher | `prof.sharma@gyanloop.edu` | `Teacher@123` |
| Student | `ananya.verma@gyanloop.edu` | `Student@123` |
| Parent | `rajesh.verma@gyanloop.edu` | `Parent@123` |

## Run Backend Tests

```bash
cd backend
pytest -v
```
