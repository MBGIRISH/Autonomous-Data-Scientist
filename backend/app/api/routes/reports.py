"""Report routes — list and serve generated reports."""

import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.db.session import get_db
from app.models.project import Project
from app.models.report import Report
from app.models.user import User

router = APIRouter(prefix="/projects/{project_id}/reports", tags=["reports"])


class ReportResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    experiment_id: uuid.UUID | None
    title: str
    format: str
    file_path: str | None
    generated_by: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("", response_model=list[ReportResponse])
async def list_reports(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> list[Report]:
    proj = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == current_user.id)
    )
    if not proj.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    result = await db.execute(
        select(Report).where(Report.project_id == project_id).order_by(Report.created_at.desc())
    )
    return list(result.scalars().all())


@router.get("/{report_id}/download")
async def download_report(
    project_id: uuid.UUID,
    report_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Report).where(Report.id == report_id, Report.project_id == project_id)
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")

    if not report.file_path or not Path(report.file_path).exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report file not found on disk")

    return FileResponse(
        path=report.file_path,
        filename=Path(report.file_path).name,
        media_type="text/html" if report.format == "html" else "application/octet-stream",
    )


@router.get("/{report_id}/view", response_class=HTMLResponse)
async def view_report(
    project_id: uuid.UUID,
    report_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> str:
    result = await db.execute(
        select(Report).where(Report.id == report_id, Report.project_id == project_id)
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")

    if report.content:
        return report.content

    if report.file_path and Path(report.file_path).exists():
        return Path(report.file_path).read_text(encoding="utf-8")

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report content not available")
