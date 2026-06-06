import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.ml_model import ModelStatus


class MLModelResponse(BaseModel):
    id: uuid.UUID
    experiment_id: uuid.UUID
    name: str
    algorithm: str
    framework: str | None
    status: ModelStatus
    version: int
    hyperparameters: dict | None
    best_hyperparameters: dict | None
    train_metrics: dict | None
    val_metrics: dict | None
    test_metrics: dict | None
    cv_scores: dict | None
    feature_importance: dict | None
    training_time_seconds: float | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ModelComparisonResponse(BaseModel):
    models: list[MLModelResponse]
    best_model_id: uuid.UUID | None
    comparison_table: list[dict]
    metric_name: str
