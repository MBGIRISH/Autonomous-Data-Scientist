import uuid
from enum import Enum as PyEnum
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.project import Project


class DatasetStatus(str, PyEnum):
    uploaded = "uploaded"
    profiling = "profiling"
    profiled = "profiled"
    cleaning = "cleaning"
    cleaned = "cleaned"
    failed = "failed"


class Dataset(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "datasets"

    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    file_format: Mapped[str | None] = mapped_column(String(50))
    status: Mapped[DatasetStatus] = mapped_column(String(50), default=DatasetStatus.uploaded, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    # Metadata populated after profiling
    num_rows: Mapped[int | None] = mapped_column(Integer)
    num_columns: Mapped[int | None] = mapped_column(Integer)
    column_types: Mapped[dict | None] = mapped_column(JSONB)
    missing_stats: Mapped[dict | None] = mapped_column(JSONB)
    profile_summary: Mapped[dict | None] = mapped_column(JSONB)
    eda_charts: Mapped[dict | None] = mapped_column(JSONB)
    cleaning_log: Mapped[list | None] = mapped_column(JSONB)

    project: Mapped["Project"] = relationship("Project", back_populates="datasets")
