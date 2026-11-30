from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field

class AlertResolveRequest(BaseModel):
    notes: str = Field(min_length=3, description="Resolution rationale or investigation outcome")

class AlertResponse(BaseModel):
    id: str
    organization_id: str
    worker_id: str
    shift_id: Optional[str] = None
    risk_assessment_id: Optional[str] = None
    category: str
    severity: str
    status: str
    title: str
    description: str
    evidence_payload: Optional[Dict[str, Any]] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None

    model_config = {"from_attributes": True}
