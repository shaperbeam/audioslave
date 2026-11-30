from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field

class ShiftCreateRequest(BaseModel):
    worker_id: str
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None
    checkpoint_interval_minutes: Optional[int] = Field(default=None, ge=15, le=480)

class CheckpointTriggerRequest(BaseModel):
    trigger_type: str = Field(default="STATIONARY_PICKUP")
    location_label: Optional[str] = Field(default="Restaurant Hub / Dark Store", max_length=255)
    stationary_confirmed: bool = Field(default=True, description="Safety check: rider must be stationary")

class CheckpointResponse(BaseModel):
    id: str
    shift_id: str
    scheduled_time: datetime
    deadline_time: datetime
    trigger_type: str
    status: str
    stationary_confirmed: bool
    location_label: Optional[str]
    completed_at: Optional[datetime]

    model_config = {"from_attributes": True}

class ShiftResponse(BaseModel):
    id: str
    organization_id: str
    worker_id: str
    status: str
    scheduled_start: datetime
    scheduled_end: Optional[datetime]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    checkpoints_count: int = 0

    model_config = {"from_attributes": True}
