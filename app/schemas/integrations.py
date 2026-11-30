from datetime import datetime
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field

class PlatformEventRequest(BaseModel):
    platform_name: str = Field(description="Swiggy, Zomato, Zepto, or Urban Company")
    event_type: str = Field(description="RIDER_ONBOARDED, SHIFT_STARTED, ARRIVED_AT_STORE, ORDER_PICKED_UP, SHIFT_ENDED")
    external_worker_id: str
    event_payload: Dict[str, Any] = Field(default_factory=dict)

class PlatformEventResponse(BaseModel):
    event_id: str
    platform_name: str
    event_type: str
    status: str
    action_taken: str
    details: Dict[str, Any] = Field(default_factory=dict)
    received_at: datetime

class PlatformConfigResponse(BaseModel):
    platform_name: str
    display_name: str
    supported_events: List[str]
    webhook_endpoint: str
    is_mock: bool = True
    description: str
