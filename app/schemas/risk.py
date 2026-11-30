from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

class TriggeredRuleResponse(BaseModel):
    rule_code: str
    weight: int
    description: str

class RiskAssessmentResponse(BaseModel):
    id: str
    attempt_id: str
    risk_score: int
    risk_category: str
    recommended_action: str
    supporting_evidence: Optional[Dict[str, Any]] = None
    triggered_rules: List[TriggeredRuleResponse] = []
    assessed_at: datetime

    model_config = {"from_attributes": True}
