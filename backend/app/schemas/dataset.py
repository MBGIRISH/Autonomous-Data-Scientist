import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.dataset import DatasetStatus


class DatasetResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    name: str
    original_filename: str
    file_size_bytes: int | None
    file_format: str | None
    status: DatasetStatus
    version: int
    num_rows: int | None
    num_columns: int | None
    column_types: dict | None
    missing_stats: dict | None
    profile_summary: dict | None
    eda_charts: dict | None
    cleaning_log: list | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DatasetUploadResponse(BaseModel):
    dataset_id: uuid.UUID
    filename: str
    status: str
    message: str


class EDARequest(BaseModel):
    dataset_id: uuid.UUID
    target_column: str | None = None
    include_correlations: bool = True
    include_distributions: bool = True
    max_categories: int = Field(default=20, ge=5, le=100)
