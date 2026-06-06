import uuid
from enum import Enum as PyEnum
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.dataset import Dataset
    from app.models.experiment import Experiment
    from app.models.report import Report
    from app.models.user import User


class ProjectStatus(str, PyEnum):
    created = "created"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class Project(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "projects"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[ProjectStatus] = mapped_column(String(50), default=ProjectStatus.created, nullable=False)
    owner_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    pipeline_config: Mapped[dict | None] = mapped_column(JSONB)
    problem_type: Mapped[str | None] = mapped_column(String(100))
    target_column: Mapped[str | None] = mapped_column(String(255))
    tags: Mapped[list | None] = mapped_column(JSONB, default=list)

    owner: Mapped["User"] = relationship("User", back_populates="projects")
    datasets: Mapped[list["Dataset"]] = relationship("Dataset", back_populates="project", lazy="selectin")
    experiments: Mapped[list["Experiment"]] = relationship("Experiment", back_populates="project", lazy="selectin")
    reports: Mapped[list["Report"]] = relationship("Report", back_populates="project", lazy="selectin")
