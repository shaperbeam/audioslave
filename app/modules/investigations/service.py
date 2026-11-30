from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.models import InvestigationCase, InvestigationNote, FraudAlert
from app.core.constants import InvestigationStatus
from app.core.exceptions import NotFoundError, TenantViolationError
from app.schemas.investigations import (
    InvestigationCaseCreateRequest, InvestigationNoteCreateRequest,
    InvestigationCaseResponse, InvestigationNoteResponse
)

class InvestigationService:
    @staticmethod
    async def create_case(
        db: AsyncSession,
        org_id: str,
        req: InvestigationCaseCreateRequest,
        assigned_user_id: Optional[str] = None
    ) -> InvestigationCase:
        alert_stmt = select(FraudAlert).where(FraudAlert.id == req.alert_id)
        alert_res = await db.execute(alert_stmt)
        alert = alert_res.scalar_one_or_none()

        if not alert:
            raise NotFoundError("Fraud Alert", req.alert_id)
        if alert.organization_id != org_id:
            raise TenantViolationError("Alert belongs to a different organization")

        case = InvestigationCase(
            alert_id=alert.id,
            assigned_user_id=assigned_user_id,
            status=InvestigationStatus.UNDER_REVIEW,
            summary=req.summary
        )
        db.add(case)
        await db.commit()
        await db.refresh(case)
        return case

    @staticmethod
    async def get_case(
        db: AsyncSession,
        org_id: str,
        case_id: str
    ) -> InvestigationCaseResponse:
        stmt = select(InvestigationCase).where(
            InvestigationCase.id == case_id
        ).options(
            selectinload(InvestigationCase.alert),
            selectinload(InvestigationCase.notes)
        )
        res = await db.execute(stmt)
        case = res.scalar_one_or_none()

        if not case:
            raise NotFoundError("Investigation Case", case_id)
        if case.alert.organization_id != org_id:
            raise TenantViolationError("Case belongs to a different organization")

        notes = [
            InvestigationNoteResponse(
                id=n.id,
                case_id=n.case_id,
                author_user_id=n.author_user_id,
                note=n.note,
                created_at=n.created_at
            )
            for n in case.notes
        ]

        return InvestigationCaseResponse(
            id=case.id,
            alert_id=case.alert_id,
            assigned_user_id=case.assigned_user_id,
            status=case.status,
            summary=case.summary,
            created_at=case.created_at,
            closed_at=case.closed_at,
            notes=notes
        )

    @staticmethod
    async def add_note(
        db: AsyncSession,
        org_id: str,
        case_id: str,
        req: InvestigationNoteCreateRequest,
        author_id: str
    ) -> InvestigationNoteResponse:
        stmt = select(InvestigationCase).where(InvestigationCase.id == case_id).options(selectinload(InvestigationCase.alert))
        res = await db.execute(stmt)
        case = res.scalar_one_or_none()

        if not case:
            raise NotFoundError("Investigation Case", case_id)
        if case.alert.organization_id != org_id:
            raise TenantViolationError("Case belongs to a different organization")

        note = InvestigationNote(
            case_id=case.id,
            author_user_id=author_id,
            note=req.note
        )
        db.add(note)
        await db.commit()
        await db.refresh(note)

        return InvestigationNoteResponse(
            id=note.id,
            case_id=note.case_id,
            author_user_id=note.author_user_id,
            note=note.note,
            created_at=note.created_at
        )

    @staticmethod
    async def list_cases(
        db: AsyncSession,
        org_id: str
    ) -> List[InvestigationCaseResponse]:
        stmt = select(InvestigationCase).join(
            FraudAlert, InvestigationCase.alert_id == FraudAlert.id
        ).where(
            FraudAlert.organization_id == org_id
        ).options(
            selectinload(InvestigationCase.notes)
        ).order_by(InvestigationCase.created_at.desc())

        res = await db.execute(stmt)
        cases = list(res.scalars().all())

        return [
            InvestigationCaseResponse(
                id=c.id,
                alert_id=c.alert_id,
                assigned_user_id=c.assigned_user_id,
                status=c.status,
                summary=c.summary,
                created_at=c.created_at,
                closed_at=c.closed_at,
                notes=[InvestigationNoteResponse.model_validate(n) for n in c.notes]
            )
            for c in cases
        ]
