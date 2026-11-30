from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.base import get_db
from app.database.models import User, RiskAssessment, VerificationAttempt, VerificationSession, Worker
from app.schemas.risk import RiskAssessmentResponse, TriggeredRuleResponse
from app.schemas.common import BaseResponse
from app.core.dependencies import get_current_user
from app.core.exceptions import NotFoundError

router = APIRouter(prefix="/risk", tags=["Risk Intelligence"])

@router.get(
    "/assessments",
    response_model=BaseResponse[List[RiskAssessmentResponse]],
    summary="List risk assessments with score and category filters"
)
async def list_risk_assessments(
    category: Optional[str] = Query(default=None),
    min_score: Optional[int] = Query(default=None, ge=0, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(RiskAssessment).join(
        VerificationAttempt, RiskAssessment.attempt_id == VerificationAttempt.id
    ).join(
        VerificationSession, VerificationAttempt.session_id == VerificationSession.id
    ).join(
        Worker, VerificationSession.worker_id == Worker.id
    ).where(
        Worker.organization_id == current_user.organization_id
    ).options(
        selectinload(RiskAssessment.rule_triggers)
    ).order_by(RiskAssessment.assessed_at.desc())

    if category:
        stmt = stmt.where(RiskAssessment.risk_category == category)
    if min_score is not None:
        stmt = stmt.where(RiskAssessment.risk_score >= min_score)

    res = await db.execute(stmt)
    assessments = list(res.scalars().all())

    items = [
        RiskAssessmentResponse(
            id=a.id,
            attempt_id=a.attempt_id,
            risk_score=a.risk_score,
            risk_category=a.risk_category,
            recommended_action=a.recommended_action,
            supporting_evidence=a.supporting_evidence,
            triggered_rules=[
                TriggeredRuleResponse(
                    rule_code=r.rule_code,
                    weight=r.weight,
                    description=r.description
                )
                for r in a.rule_triggers
            ],
            assessed_at=a.assessed_at
        )
        for a in assessments
    ]
    return BaseResponse(success=True, message="Risk assessments retrieved", data=items)

@router.get(
    "/workers/{id}",
    response_model=BaseResponse[Optional[RiskAssessmentResponse]],
    summary="Retrieve latest risk assessment for a specific worker"
)
async def get_worker_latest_risk(
    id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(RiskAssessment).join(
        VerificationAttempt, RiskAssessment.attempt_id == VerificationAttempt.id
    ).join(
        VerificationSession, VerificationAttempt.session_id == VerificationSession.id
    ).where(
        VerificationSession.worker_id == id
    ).options(
        selectinload(RiskAssessment.rule_triggers)
    ).order_by(RiskAssessment.assessed_at.desc())

    res = await db.execute(stmt)
    assessment = res.scalars().first()

    if not assessment:
        return BaseResponse(success=True, message="No assessments for this worker", data=None)

    resp = RiskAssessmentResponse(
        id=assessment.id,
        attempt_id=assessment.attempt_id,
        risk_score=assessment.risk_score,
        risk_category=assessment.risk_category,
        recommended_action=assessment.recommended_action,
        supporting_evidence=assessment.supporting_evidence,
        triggered_rules=[
            TriggeredRuleResponse(
                rule_code=r.rule_code,
                weight=r.weight,
                description=r.description
            )
            for r in assessment.rule_triggers
        ],
        assessed_at=assessment.assessed_at
    )
    return BaseResponse(success=True, message="Latest risk assessment retrieved", data=resp)
