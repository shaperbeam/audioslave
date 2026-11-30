from datetime import datetime, timezone
from typing import List, Optional, Tuple
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.models import FraudAlert, RiskAssessment, Worker, Shift
from app.core.constants import AlertStatus, AlertSeverity
from app.core.exceptions import NotFoundError, TenantViolationError
from app.modules.risk.engine import RiskAssessmentResult

class AlertService:
    @staticmethod
    async def create_alert_from_risk(
        db: AsyncSession,
        org_id: str,
        worker_id: str,
        shift_id: Optional[str],
        assessment_id: str,
        risk_eval: RiskAssessmentResult
    ) -> Optional[FraudAlert]:
        """Automatically dispatches a FraudAlert if risk score warrants investigation."""
        if not risk_eval.should_alert:
            return None

        title = f"Fraud Alert: {risk_eval.alert_category or 'High Risk Verification'}"
        description = (
            f"Verification flagged with Risk Score {risk_eval.risk_score}/100 ({risk_eval.risk_category}). "
            f"Recommended Action: {risk_eval.recommended_action}. "
            f"Rules triggered: {', '.join(r.rule_code for r in risk_eval.triggered_rules)}."
        )

        alert = FraudAlert(
            organization_id=org_id,
            worker_id=worker_id,
            shift_id=shift_id,
            risk_assessment_id=assessment_id,
            category=risk_eval.alert_category or "SPEAKER_MISMATCH",
            severity=risk_eval.alert_severity or AlertSeverity.HIGH,
            status=AlertStatus.OPEN,
            title=title,
            description=description,
            evidence_payload=risk_eval.supporting_evidence
        )
        db.add(alert)
        await db.commit()
        await db.refresh(alert)
        return alert

    @staticmethod
    async def list_alerts(
        db: AsyncSession,
        org_id: str,
        status_filter: Optional[str] = None,
        severity_filter: Optional[str] = None,
        skip: int = 0,
        limit: int = 50
    ) -> List[FraudAlert]:
        stmt = select(FraudAlert).where(FraudAlert.organization_id == org_id)
        if status_filter:
            stmt = stmt.where(FraudAlert.status == status_filter)
        if severity_filter:
            stmt = stmt.where(FraudAlert.severity == severity_filter)

        stmt = stmt.order_by(FraudAlert.created_at.desc()).offset(skip).limit(limit)
        res = await db.execute(stmt)
        return list(res.scalars().all())

    @staticmethod
    async def get_alert(db: AsyncSession, org_id: str, alert_id: str) -> FraudAlert:
        stmt = select(FraudAlert).where(FraudAlert.id == alert_id)
        res = await db.execute(stmt)
        alert = res.scalar_one_or_none()
        if not alert:
            raise NotFoundError("Fraud Alert", alert_id)
        if alert.organization_id != org_id:
            raise TenantViolationError("Alert belongs to a different organization")
        return alert

    @staticmethod
    async def acknowledge_alert(db: AsyncSession, org_id: str, alert_id: str) -> FraudAlert:
        alert = await AlertService.get_alert(db, org_id, alert_id)
        alert.status = AlertStatus.ACKNOWLEDGED
        await db.commit()
        await db.refresh(alert)
        return alert

    @staticmethod
    async def resolve_alert(
        db: AsyncSession,
        org_id: str,
        alert_id: str,
        notes: str
    ) -> FraudAlert:
        alert = await AlertService.get_alert(db, org_id, alert_id)
        alert.status = AlertStatus.RESOLVED
        alert.resolved_at = datetime.now(timezone.utc)
        if alert.evidence_payload is None:
            alert.evidence_payload = {}
        alert.evidence_payload["resolution_notes"] = notes
        await db.commit()
        await db.refresh(alert)
        return alert
