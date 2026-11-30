from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

class OrganizationCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    slug: str = Field(min_length=2, max_length=100)

class OrganizationUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    status: Optional[str] = None

class OrganizationResponse(BaseModel):
    id: str
    name: str
    slug: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

class ApiKeyCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    expires_in_days: Optional[int] = Field(default=365, ge=1, le=3650)

class ApiKeyResponse(BaseModel):
    id: str
    organization_id: str
    name: str
    prefix: str
    is_active: bool
    created_at: datetime
    expires_at: Optional[datetime]
    raw_api_key: Optional[str] = None  # Returned only once upon creation

    model_config = {"from_attributes": True}
