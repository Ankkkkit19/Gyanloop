import uuid
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.core.email import send_email
from app.models.phase3 import Notice, NoticeRead, Notification
from app.models.user import User

router = APIRouter(tags=["Notices & Notifications"])


class NoticeCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    body: str = Field(min_length=2)
    audience_role: str = "all"
    is_pinned: bool = False
    send_email: bool = False


@router.get("/notices")
async def list_notices(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Notice, User).join(User, User.id == Notice.author_id).order_by(
        Notice.is_pinned.desc(), Notice.created_at.desc()
    )
    if current_user.role != "admin":
        stmt = stmt.where(Notice.audience_role.in_(["all", current_user.role]))

    reads_res = await db.execute(select(NoticeRead.notice_id).where(NoticeRead.user_id == current_user.id))
    read_ids = set(reads_res.scalars().all())

    rows = (await db.execute(stmt)).all()
    return [
        {
            "id": str(n.id),
            "title": n.title,
            "body": n.body,
            "audience_role": n.audience_role,
            "is_pinned": n.is_pinned,
            "author_name": author.full_name,
            "is_read": n.id in read_ids,
            "created_at": n.created_at.isoformat(),
        }
        for n, author in rows
    ]


@router.post("/notices", status_code=status.HTTP_201_CREATED)
async def create_notice(
    payload: NoticeCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    notice = Notice(
        author_id=current_user.id,
        title=payload.title.strip(),
        body=payload.body.strip(),
        audience_role=payload.audience_role,
        is_pinned=payload.is_pinned,
        send_email=payload.send_email,
    )
    db.add(notice)
    await db.flush()

    # Fan out in-app notifications (and optional email)
    user_stmt = select(User).where(User.is_active.is_(True))
    if payload.audience_role != "all":
        user_stmt = user_stmt.where(User.role == payload.audience_role)
    recipients = list((await db.execute(user_stmt)).scalars().all())

    for recipient in recipients:
        db.add(
            Notification(
                user_id=recipient.id,
                type="notice",
                title=notice.title,
                body=notice.body[:200],
                link_url="/notices",
                email_sent=payload.send_email,
            )
        )
        if payload.send_email:
            background_tasks.add_task(send_email, recipient.email, f"[Gyanloop Notice] {notice.title}", notice.body)

    await db.commit()
    return {"id": str(notice.id), "notified_count": len(recipients)}


@router.post("/notices/{notice_id}/read")
async def mark_notice_read(
    notice_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    existing = await db.execute(
        select(NoticeRead).where(NoticeRead.notice_id == notice_id, NoticeRead.user_id == current_user.id)
    )
    if existing.scalar_one_or_none() is None:
        db.add(NoticeRead(notice_id=notice_id, user_id=current_user.id))
        await db.commit()
    return {"status": "read"}


@router.get("/notifications")
async def list_notifications(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Notification)
        .where(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(40)
    )
    items = list(res.scalars().all())
    return [
        {
            "id": str(n.id),
            "type": n.type,
            "title": n.title,
            "body": n.body,
            "link_url": n.link_url,
            "is_read": n.is_read,
            "email_sent": n.email_sent,
            "created_at": n.created_at.isoformat(),
        }
        for n in items
    ]


@router.post("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Notification).where(Notification.id == notification_id, Notification.user_id == current_user.id)
    )
    notif = res.scalar_one_or_none()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found.")
    notif.is_read = True
    await db.commit()
    return {"status": "read"}
