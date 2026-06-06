import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.experiment import ExperimentStatus


class ExperimentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    dataset_id: uuid.UUID
    target_column: str
    problem_type: str | None = None
    config: dict | None = None


class ExperimentResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    name: str
    description: str | None
    status: ExperimentStatus
    problem_type: str | None
    target_column: str | None
    config: dict | None
    agent_logs: list | None
    best_model_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ExperimentStatusUpdate(BaseModel):
    status: ExperimentStatus
    log_entry: dict | None = None


class AgentLogEntry(BaseModel):
    agent: str
    status: str
    message: str
    data: dict | None = None
    timestamp: datetime
