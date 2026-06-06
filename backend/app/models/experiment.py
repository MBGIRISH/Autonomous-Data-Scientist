import uuid
from enum import Enum as PyEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.ml_model import MLModel
    from app.models.project import Project


class ExperimentStatus(str, PyEnum):
    pending = "pending"
    planning = "planning"
    cleaning = "cleaning"
    eda = "eda"
    feature_engineering = "feature_engineering"
    model_selection = "model_selection"
    training = "training"
    hyperparameter_tuning = "hyperparameter_tuning"
    evaluation = "evaluation"
    explainability = "explainability"
    report_generation = "report_generation"
    completed = "completed"
    failed = "failed"


class Experiment(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "experiments"

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        String(100), default=ExperimentStatus.pending.value, nullable=False
    )
    problem_type: Mapped[str | None] = mapped_column(String(100))
    target_column: Mapped[str | None] = mapped_column(String(255))
    config: Mapped[dict | None] = mapped_column(JSONB)
    agent_logs: Mapped[list | None] = mapped_column(JSONB, default=list)
    pipeline_state: Mapped[dict | None] = mapped_column(JSONB)
    best_model_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ml_models.id"), nullable=True
    )

    project: Mapped["Project"] = relationship("Project", back_populates="experiments")
    models: Mapped[list["MLModel"]] = relationship(
        "MLModel",
        back_populates="experiment",
        foreign_keys="MLModel.experiment_id",
        lazy="selectin",
    )
