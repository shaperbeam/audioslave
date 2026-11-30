from typing import Dict, Any, List
from pydantic import BaseModel

class AnalyticsOverviewResponse(BaseModel):
    total_workers: int
    active_workers: int
    enrolled_workers: int
    active_shifts: int
    total_verifications: int
    passed_verifications: int
    failed_verifications: int
    speaker_mismatches: int
    deepfakes_detected: int
    replays_detected: int
    open_alerts: int
    resolved_alerts: int
    verification_success_rate_percent: float
    fraud_distribution: Dict[str, int]
