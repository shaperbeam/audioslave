from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from app.core.config import settings
from app.core.constants import RiskCategory, RecommendedAction, AlertCategory, AlertSeverity

class TriggeredRule:
    def __init__(self, rule_code: str, weight: int, description: str):
        self.rule_code = rule_code
        self.weight = weight
        self.description = description

class RiskAssessmentResult:
    def __init__(
        self,
        risk_score: int,  # 0 to 100
        risk_category: str,  # LOW, MEDIUM, HIGH, CRITICAL
        recommended_action: str,  # ALLOW, STEP_UP_SELFIE, FREEZE_SHIFT, INVESTIGATE
        triggered_rules: List[TriggeredRule],
        supporting_evidence: Dict[str, Any],
        should_alert: bool,
        alert_category: Optional[str] = None,
        alert_severity: Optional[str] = None
    ):
        self.risk_score = risk_score
        self.risk_category = risk_category
        self.recommended_action = recommended_action
        self.triggered_rules = triggered_rules
        self.supporting_evidence = supporting_evidence
        self.should_alert = should_alert
        self.alert_category = alert_category
        self.alert_severity = alert_severity

class RiskEngine:
    """
    Deterministic, configurable rules-based risk scoring engine.
    Combines multi-engine signals (Eidos biometrics, Aletheia deepfake, Challenge, Liveness)
    into a calibrated score (0-100) and actionable next steps.
    Adheres to: 'A score is evidence, not proof.'
    """

    @classmethod
    def evaluate(
        cls,
        challenge_match: bool,
        is_duplicate_audio: bool,
        eidos_verdict: Optional[str],
        eidos_score: Optional[float],
        aletheia_verdict: Optional[str],
        aletheia_score: Optional[float],
        clipping_detected: bool = False,
        snr_db: float = 25.0
    ) -> RiskAssessmentResult:
        rules: List[TriggeredRule] = []
        raw_score = 0

        # Rule 1: Replay Attack (Duplicate Audio Hash)
        if is_duplicate_audio:
            r = TriggeredRule(
                rule_code="RULE_REPLAY_DETECTED",
                weight=55,
                description="Identical audio hash previously observed in another session (Audio Replay)."
            )
            rules.append(r)
            raw_score += r.weight

        # Rule 2: Deepfake / Synthetic Voice Detected
        if aletheia_verdict and (aletheia_verdict.upper() == "FAKE" or (aletheia_score and aletheia_score >= 0.5)):
            r = TriggeredRule(
                rule_code="RULE_DEEPFAKE_SYNTHETIC",
                weight=50,
                description=f"Aletheia flagged synthetic audio characteristics (Synthetic Score: {aletheia_score})."
            )
            rules.append(r)
            raw_score += r.weight
        elif aletheia_verdict and aletheia_verdict.upper() == "SUSPICIOUS":
            r = TriggeredRule(
                rule_code="RULE_DEEPFAKE_SUSPICIOUS",
                weight=25,
                description=f"Aletheia detected borderline synthetic anomalies (Synthetic Score: {aletheia_score})."
            )
            rules.append(r)
            raw_score += r.weight

        # Rule 3: Eidos Speaker Biometric Mismatch
        threshold = settings.EIDOS_SIMILARITY_THRESHOLD
        if eidos_verdict and (eidos_verdict.upper() == "NO_MATCH" or (eidos_score is not None and eidos_score < threshold)):
            r = TriggeredRule(
                rule_code="RULE_SPEAKER_MISMATCH",
                weight=50,
                description=f"Eidos speaker voiceprint mismatch (Score: {eidos_score} < Threshold: {threshold}). Potential proxy worker."
            )
            rules.append(r)
            raw_score += r.weight

        # Rule 4: Challenge Verification Failed
        if not challenge_match:
            r = TriggeredRule(
                rule_code="RULE_CHALLENGE_FAILED",
                weight=15,
                description="Worker failed to speak the designated single-use verification phrase."
            )
            rules.append(r)
            raw_score += r.weight

        # Rule 5: Signal Distortion / Clipping
        if clipping_detected:
            r = TriggeredRule(
                rule_code="RULE_SIGNAL_CLIPPING",
                weight=10,
                description="Audio signal saturation / digital clipping detected."
            )
            rules.append(r)
            raw_score += r.weight

        # Bound score between 0 and 100
        risk_score = min(100, raw_score)

        # Categorize
        if risk_score >= 80:
            category = RiskCategory.CRITICAL
            action = RecommendedAction.FREEZE_SHIFT
            should_alert = True
            severity = AlertSeverity.CRITICAL
        elif risk_score >= 50:
            category = RiskCategory.HIGH
            action = RecommendedAction.INVESTIGATE
            should_alert = True
            severity = AlertSeverity.HIGH
        elif risk_score >= 15:
            category = RiskCategory.MEDIUM
            action = RecommendedAction.STEP_UP_SELFIE
            should_alert = False
            severity = None
        else:
            category = RiskCategory.LOW
            action = RecommendedAction.ALLOW
            should_alert = False
            severity = None

        # Determine Primary Alert Category
        alert_category = None
        if should_alert:
            if is_duplicate_audio:
                alert_category = AlertCategory.REPLAY_SUSPICION
            elif aletheia_verdict and aletheia_verdict.upper() == "FAKE":
                alert_category = AlertCategory.DEEPFAKE_INDICATION
            elif eidos_verdict and eidos_verdict.upper() == "NO_MATCH":
                alert_category = AlertCategory.SPEAKER_MISMATCH
            else:
                alert_category = AlertCategory.MULTIPLE_FAILED_VERIFICATIONS

        evidence = {
            "eidos_verdict": eidos_verdict,
            "eidos_score": eidos_score,
            "aletheia_verdict": aletheia_verdict,
            "aletheia_score": aletheia_score,
            "challenge_match": challenge_match,
            "is_duplicate_audio": is_duplicate_audio,
            "clipping_detected": clipping_detected,
            "snr_db": snr_db
        }

        return RiskAssessmentResult(
            risk_score=risk_score,
            risk_category=category,
            recommended_action=action,
            triggered_rules=rules,
            supporting_evidence=evidence,
            should_alert=should_alert,
            alert_category=alert_category,
            alert_severity=severity
        )
