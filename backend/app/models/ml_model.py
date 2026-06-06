import uuid
from enum import Enum as PyEnum
from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.experiment import Experiment


class ModelStatus(str, PyEnum):
    training = "training"
    trained = "trained"
    tuning = "tuning"
    tuned = "tuned"
    evaluated = "evaluated"
    failed = "failed"
    deployed = "deployed"


class MLModel(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "ml_models"

    experiment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("experiments.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(100), nullable=False)
    framework: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[ModelStatus] = mapped_column(String(50), default=ModelStatus.training, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    # Hyperparameters
    hyperparameters: Mapped[dict | None] = mapped_column(JSONB)
    best_hyperparameters: Mapped[dict | None] = mapped_column(JSONB)

    # Metrics
    train_metrics: Mapped[dict | None] = mapped_column(JSONB)
    val_metrics: Mapped[dict | None] = mapped_column(JSONB)
    test_metrics: Mapped[dict | None] = mapped_column(JSONB)
    cv_scores: Mapped[dict | None] = mapped_column(JSONB)

    # Artifacts
    model_path: Mapped[str | None] = mapped_column(Text)
    feature_importance: Mapped[dict | None] = mapped_column(JSONB)
    shap_values_path: Mapped[str | None] = mapped_column(Text)
    training_time_seconds: Mapped[float | None] = mapped_column(Float)
    optuna_study_name: Mapped[str | None] = mapped_column(String(255))

    experiment: Mapped["Experiment"] = relationship("Experiment", back_populates="models", foreign_keys=[experiment_id])
