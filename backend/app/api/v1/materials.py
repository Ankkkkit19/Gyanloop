import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, get_linked_student_ids, require_roles
from app.core.database import get_db
from app.core.storage import ALLOWED_DOC_TYPES, storage_service, validate_and_read_upload
from app.models.academic import Enrollment, Subject, TeacherAssignment
from app.models.phase3 import StudyMaterial
from app.models.user import User

router = APIRouter(prefix="/materials", tags=["Study Materials"])


@router.get("")
async def list_materials(
    subject_id: uuid.UUID | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(StudyMaterial, Subject)
        .join(Subject, Subject.id == StudyMaterial.subject_id)
        .order_by(StudyMaterial.unit_number, StudyMaterial.created_at.desc())
    )
    if subject_id:
        stmt = stmt.where(StudyMaterial.subject_id == subject_id)

    if current_user.role == "teacher":
        assigned_subjs = select(TeacherAssignment.subject_id).where(TeacherAssignment.teacher_id == current_user.id)
        stmt = stmt.where(StudyMaterial.subject_id.in_(assigned_subjs))
    elif current_user.role == "student":
        enr_subjs = select(Enrollment.subject_id).where(
            Enrollment.student_id == current_user.id, Enrollment.status == "active"
        )
        stmt = stmt.where(StudyMaterial.subject_id.in_(enr_subjs))
    elif current_user.role == "parent":
        ward_ids = await get_linked_student_ids(db, current_user.id)
        if not ward_ids:
            return []
        enr_subjs = select(Enrollment.subject_id).where(
            Enrollment.student_id.in_(ward_ids), Enrollment.status == "active"
        )
        stmt = stmt.where(StudyMaterial.subject_id.in_(enr_subjs))

    rows = (await db.execute(stmt)).all()
    return [
        {
            "id": str(m.id),
            "subject_id": str(m.subject_id),
            "subject_code": s.code,
            "subject_name": s.name,
            "unit_number": m.unit_number,
            "unit_title": m.unit_title,
            "title": m.title,
            "description": m.description,
            "material_type": m.material_type,
            "file_name": m.file_name,
            "external_url": m.external_url,
            "created_at": m.created_at.isoformat(),
        }
        for m, s in rows
    ]


@router.post("", status_code=status.HTTP_201_CREATED)
async def upload_material(
    subject_id: uuid.UUID = Form(...),
    unit_number: int = Form(1),
    unit_title: str = Form(...),
    title: str = Form(...),
    description: str | None = Form(default=None),
    material_type: str = Form(default="pdf"),
    external_url: str | None = Form(default=None),
    file: UploadFile | None = File(default=None),
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role == "teacher":
        ta = await db.execute(
            select(TeacherAssignment.id).where(
                TeacherAssignment.teacher_id == current_user.id,
                TeacherAssignment.subject_id == subject_id,
            )
        )
        if ta.scalar_one_or_none() is None:
            raise HTTPException(status_code=403, detail="Not assigned to this subject.")

    file_key = None
    file_name = None
    if file is not None:
        data, content_type, safe_name = await validate_and_read_upload(
            file, allowed_types=ALLOWED_DOC_TYPES, max_mb=25
        )
        file_key = await storage_service.save_file("materials", data, safe_name, content_type)
        file_name = safe_name

    mat = StudyMaterial(
        subject_id=subject_id,
        teacher_id=current_user.id,
        unit_number=unit_number,
        unit_title=unit_title.strip(),
        title=title.strip(),
        description=description,
        material_type=material_type,
        file_key=file_key,
        file_name=file_name,
        external_url=external_url,
    )
    db.add(mat)
    await db.commit()
    await db.refresh(mat)
    return {"id": str(mat.id), "title": mat.title}


@router.get("/{material_id}/download")
async def download_material(
    material_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(StudyMaterial).where(StudyMaterial.id == material_id))
    mat = res.scalar_one_or_none()
    if not mat or not mat.file_key:
        raise HTTPException(status_code=404, detail="Material file not found.")
    data = await storage_service.read_file(mat.file_key)
    return Response(
        content=data,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{mat.file_name or "material"}"'},
    )
