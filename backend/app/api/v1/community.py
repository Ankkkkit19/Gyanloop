import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.academic import Subject
from app.models.phase4 import Conversation, DoubtReply, DoubtThread, Message
from app.models.user import User

router = APIRouter(tags=["Doubt Forum & Messaging"])


class ThreadCreate(BaseModel):
    subject_id: uuid.UUID
    title: str = Field(min_length=3, max_length=200)
    body: str = Field(min_length=3)


class ReplyCreate(BaseModel):
    body: str = Field(min_length=1)


class MessageCreate(BaseModel):
    recipient_id: uuid.UUID
    body: str = Field(min_length=1)


# --- Module 12: Doubt Forum ---
@router.get("/doubts")
async def list_doubts(
    subject_id: uuid.UUID | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(DoubtThread, Subject, User)
        .join(Subject, Subject.id == DoubtThread.subject_id)
        .join(User, User.id == DoubtThread.author_id)
        .order_by(DoubtThread.created_at.desc())
    )
    if subject_id:
        stmt = stmt.where(DoubtThread.subject_id == subject_id)

    rows = (await db.execute(stmt)).all()
    items = []
    for th, subj, author in rows:
        reps = (
            await db.execute(
                select(DoubtReply, User)
                .join(User, User.id == DoubtReply.author_id)
                .where(DoubtReply.thread_id == th.id)
                .order_by(DoubtReply.created_at)
            )
        ).all()
        items.append(
            {
                "id": str(th.id),
                "subject_code": subj.code,
                "title": th.title,
                "body": th.body,
                "author_name": author.full_name,
                "is_resolved": th.is_resolved,
                "created_at": th.created_at.isoformat(),
                "replies": [
                    {
                        "id": str(r.id),
                        "author_name": ru.full_name,
                        "is_teacher_reply": r.is_teacher_reply,
                        "body": r.body,
                    }
                    for r, ru in reps
                ],
            }
        )
    return items


@router.post("/doubts", status_code=status.HTTP_201_CREATED)
async def create_doubt(
    payload: ThreadCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    th = DoubtThread(
        subject_id=payload.subject_id,
        author_id=current_user.id,
        title=payload.title.strip(),
        body=payload.body.strip(),
    )
    db.add(th)
    await db.commit()
    await db.refresh(th)
    return {"id": str(th.id)}


@router.post("/doubts/{thread_id}/replies", status_code=status.HTTP_201_CREATED)
async def reply_doubt(
    thread_id: uuid.UUID,
    payload: ReplyCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rep = DoubtReply(
        thread_id=thread_id,
        author_id=current_user.id,
        body=payload.body.strip(),
        is_teacher_reply=current_user.role in {"teacher", "admin"},
    )
    db.add(rep)
    await db.commit()
    return {"id": str(rep.id)}


@router.post("/doubts/{thread_id}/resolve")
async def resolve_doubt(
    thread_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    th = (await db.execute(select(DoubtThread).where(DoubtThread.id == thread_id))).scalar_one_or_none()
    if not th:
        raise HTTPException(status_code=404, detail="Thread not found.")
    if th.author_id != current_user.id and current_user.role not in {"teacher", "admin"}:
        raise HTTPException(status_code=403, detail="Not permitted.")
    th.is_resolved = True
    await db.commit()
    return {"is_resolved": True}


# --- Module 13: Teacher-Student Messaging ---
@router.get("/messages/contacts")
async def list_message_contacts(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    target_role = "teacher" if current_user.role == "student" else "student"
    res = await db.execute(select(User).where(User.role == target_role, User.is_active.is_(True)).limit(50))
    return [{"id": str(u.id), "full_name": u.full_name, "role": u.role} for u in res.scalars().all()]


@router.get("/messages/conversations")
async def list_conversations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Conversation).where(
            or_(Conversation.participant_a == current_user.id, Conversation.participant_b == current_user.id)
        )
    )
    convs = list(res.scalars().all())
    output = []
    for c in convs:
        other_id = c.participant_b if c.participant_a == current_user.id else c.participant_a
        other = (await db.execute(select(User).where(User.id == other_id))).scalar_one()
        msgs = (
            await db.execute(
                select(Message, User)
                .join(User, User.id == Message.sender_id)
                .where(Message.conversation_id == c.id)
                .order_by(Message.created_at)
            )
        ).all()
        output.append(
            {
                "id": str(c.id),
                "other_user": {"id": str(other.id), "full_name": other.full_name, "role": other.role},
                "messages": [
                    {
                        "id": str(m.id),
                        "sender_id": str(m.sender_id),
                        "sender_name": su.full_name,
                        "body": m.body,
                        "created_at": m.created_at.isoformat(),
                    }
                    for m, su in msgs
                ],
            }
        )
    return output


@router.post("/messages/send", status_code=status.HTTP_201_CREATED)
async def send_direct_message(
    payload: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    a, b = sorted([current_user.id, payload.recipient_id], key=str)
    conv = (
        await db.execute(select(Conversation).where(Conversation.participant_a == a, Conversation.participant_b == b))
    ).scalar_one_or_none()
    if not conv:
        conv = Conversation(participant_a=a, participant_b=b)
        db.add(conv)
        await db.flush()

    msg = Message(conversation_id=conv.id, sender_id=current_user.id, body=payload.body.strip())
    db.add(msg)
    await db.commit()
    return {"conversation_id": str(conv.id), "message_id": str(msg.id)}
