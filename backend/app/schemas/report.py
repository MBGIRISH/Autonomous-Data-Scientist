import uuid
from datetime import datetime

from pydantic import BaseModel


class ReportResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    experiment_id: uuid.UUID | None = None
    title: str
    format: str
    file_path: str | None = None
    generated_by: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
