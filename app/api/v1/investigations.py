from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.base import get_db
from app.database.models import User
from app.schemas.investigations import (
    InvestigationCaseCreateRequest, InvestigationNoteCreateRequest,
    InvestigationCaseResponse, InvestigationNoteResponse
)
from app.schemas.common import BaseResponse
from app.modules.investigations.service import InvestigationService
from app.core.dependencies import get_current_user, require_roles

router = APIRouter(prefix="/investigations", tags=["Investigation Case Management"])

@router.post(
    "",
    response_model=BaseResponse[InvestigationCaseResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new investigation case from an alert"
)
async def create_investigation_case(
    req: InvestigationCaseCreateRequest,
    current_user: User = Depends(require_roles("INVESTIGATOR", "SECURITY_ANALYST", "ORGANIZATION_ADMIN", "SUPER_ADMIN")),
    db: AsyncSession = Depends(get_db)
):
    case = await InvestigationService.create_case(
        db, current_user.organization_id, req, assigned_user_id=current_user.id
    )
    details = await InvestigationService.get_case(db, current_user.organization_id, case.id)
    return BaseResponse(
        success=True,
        message="Investigation case opened",
        data=details
    )

@router.get(
    "",
    response_model=BaseResponse[List[InvestigationCaseResponse]],
    summary="List all investigation cases"
)
async def list_investigation_cases(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    cases = await InvestigationService.list_cases(db, current_user.organization_id)
    return BaseResponse(
        success=True,
        message="Investigation cases retrieved",
        data=cases
    )

@router.get(
    "/{id}",
    response_model=BaseResponse[InvestigationCaseResponse],
    summary="Get investigation case details and notes"
)
async def get_investigation_case(
    id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    case = await InvestigationService.get_case(db, current_user.organization_id, id)
    return BaseResponse(
        success=True,
        message="Case retrieved",
        data=case
    )

@router.post(
    "/{id}/notes",
    response_model=BaseResponse[InvestigationNoteResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Add an analyst audit note to an active investigation"
)
async def add_investigation_note(
    id: str,
    req: InvestigationNoteCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    note = await InvestigationService.add_note(
        db, current_user.organization_id, id, req, author_id=current_user.id
    )
    return BaseResponse(
        success=True,
        message="Investigation note added",
        data=note
    )
