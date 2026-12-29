from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text
from app.api.v1 import (
    academics,
    admin,
    assignments,
    attendance,
    auth,
    campus_ops,
    community,
    exams,
    leaves_calendar,
    materials,
    notices,
    public,
    quizzes,
    timetable,
    users,
)
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.core.rate_limit import limiter

settings = get_settings()

app = FastAPI(
    title="Gyanloop API",
    description="Where teaching and learning stay connected.",
    version="0.1.0",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "https://gyanloopai.netlify.app",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(public.router, prefix=settings.API_V1_PREFIX)
app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
app.include_router(users.router, prefix=settings.API_V1_PREFIX)
app.include_router(admin.router, prefix=settings.API_V1_PREFIX)
app.include_router(academics.router, prefix=settings.API_V1_PREFIX)
app.include_router(attendance.router, prefix=settings.API_V1_PREFIX)
app.include_router(assignments.router, prefix=settings.API_V1_PREFIX)
app.include_router(exams.router, prefix=settings.API_V1_PREFIX)
app.include_router(materials.router, prefix=settings.API_V1_PREFIX)
app.include_router(timetable.router, prefix=settings.API_V1_PREFIX)
app.include_router(notices.router, prefix=settings.API_V1_PREFIX)
app.include_router(quizzes.router, prefix=settings.API_V1_PREFIX)
app.include_router(community.router, prefix=settings.API_V1_PREFIX)
app.include_router(leaves_calendar.router, prefix=settings.API_V1_PREFIX)
app.include_router(campus_ops.router, prefix=settings.API_V1_PREFIX)


@app.get("/api/v1/health", tags=["Health"])
async def health_check():
    async with AsyncSessionLocal() as session:
        await session.execute(text("SELECT 1"))
    return {"status": "ok", "service": "gyanloop-api"}
