from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field

class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=255)
    organization_name: Optional[str] = None
    organization_slug: Optional[str] = None
    roles: List[str] = Field(default=["ORGANIZATION_ADMIN"])

class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user_id: str
    organization_id: str
    roles: List[str]

class RefreshTokenRequest(BaseModel):
    refresh_token: str

class UserResponse(BaseModel):
    id: str
    organization_id: str
    email: str
    full_name: str
    is_active: bool
    roles: List[str]

    model_config = {"from_attributes": True}
