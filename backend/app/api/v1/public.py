from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.rate_limit import limiter
from app.models.academic import Course, PublicAnnouncement, Subject
from app.schemas.academic import PublicAnnouncementOut, PublicSearchResponse

router = APIRouter(prefix="/public", tags=["Public"])


@router.get("/ticker", response_model=list[PublicAnnouncementOut])
@limiter.limit("60/minute")
async def get_ticker(request: Request, db: AsyncSession = Depends(get_db)):
    res = await db.execute(
        select(PublicAnnouncement)
        .where(PublicAnnouncement.is_active.is_(True), PublicAnnouncement.is_ticker.is_(True))
        .order_by(PublicAnnouncement.created_at.desc())
        .limit(10)
    )
    return list(res.scalars().all())


@router.get("/search", response_model=PublicSearchResponse)
@limiter.limit("30/minute")
async def public_search(
    request: Request,
    q: str = Query(min_length=1, max_length=100),
    db: AsyncSession = Depends(get_db),
):
    """Public search returns only non-personal catalog & announcement records."""
    term = f"%{q.strip()}%"

    courses_res = await db.execute(
        select(Course)
        .where(or_(Course.name.ilike(term), Course.code.ilike(term)))
        .limit(10)
    )
    subjects_res = await db.execute(
        select(Subject)
        .where(or_(Subject.name.ilike(term), Subject.code.ilike(term)))
        .limit(10)
    )
    announcements_res = await db.execute(
        select(PublicAnnouncement)
        .where(
            PublicAnnouncement.is_active.is_(True),
            or_(PublicAnnouncement.title.ilike(term), PublicAnnouncement.summary.ilike(term)),
        )
        .order_by(PublicAnnouncement.created_at.desc())
        .limit(10)
    )

    return PublicSearchResponse(
        courses=list(courses_res.scalars().all()),
        subjects=list(subjects_res.scalars().all()),
        announcements=list(announcements_res.scalars().all()),
    )
