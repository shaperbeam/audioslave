from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel, Field

class WorkerCreateRequest(BaseModel):
    external_worker_id: str = Field(min_length=1, max_length=100, description="Platform identifier (e.g. SWIGGY_BLR_9841)")
    name: str = Field(min_length=2, max_length=255)
    phone_number: str = Field(min_length=10, max_length=20)
    gig_platform: str = Field(default="Swiggy", max_length=100)

class WorkerUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    phone_number: Optional[str] = Field(default=None, min_length=10, max_length=20)
    account_status: Optional[str] = Field(default=None)

class WorkerConsentRequest(BaseModel):
    consent_type: str = Field(default="VOICE_BIOMETRICS")
    is_granted: bool = Field(default=True)
    consent_text: str = Field(min_length=10, description="Legal text consented to by worker")

class WorkerConsentResponse(BaseModel):
    id: str
    worker_id: str
    consent_type: str
    is_granted: bool
    consent_text: str
    ip_address: Optional[str]
    timestamp: datetime

    model_config = {"from_attributes": True}

class WorkerResponse(BaseModel):
    id: str
    organization_id: str
    external_worker_id: str
    name: str
    phone_number: str
    gig_platform: str
    account_status: str
    enrollment_status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

class WorkerHistoryResponse(BaseModel):
    worker: WorkerResponse
    active_enrollment_id: Optional[str] = None
    speaker_id: Optional[str] = None
    consents: List[WorkerConsentResponse]
    enrollments_count: int
    shifts_count: int
    verifications_count: int
