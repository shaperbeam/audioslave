from typing import Optional, List
from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.base import get_db
from app.database.models import User
from app.schemas.workers import (
    WorkerCreateRequest, WorkerUpdateRequest, WorkerConsentRequest,
    WorkerResponse, WorkerHistoryResponse, WorkerConsentResponse
)
from app.schemas.common import BaseResponse, PaginatedResponse
from app.modules.workers.service import WorkerService
from app.core.dependencies import get_current_user, require_roles

router = APIRouter(prefix="/workers", tags=["Workers"])

@router.post(
    "",
    response_model=BaseResponse[WorkerResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Register a new gig delivery partner"
)
async def create_worker(
    req: WorkerCreateRequest,
    current_user: User = Depends(require_roles("ORGANIZATION_ADMIN", "PLATFORM_OPERATOR", "SUPER_ADMIN")),
    db: AsyncSession = Depends(get_db)
):
    worker = await WorkerService.create_worker(db, current_user.organization_id, req)
    return BaseResponse(
        success=True,
        message="Worker registered successfully",
        data=WorkerResponse.model_validate(worker)
    )

@router.get(
    "",
    response_model=BaseResponse[PaginatedResponse[WorkerResponse]],
    summary="List workers with platform filters and pagination"
)
async def list_workers(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    platform: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    skip = (page - 1) * page_size
    workers, total = await WorkerService.list_workers(
        db, current_user.organization_id, skip=skip, limit=page_size, platform=platform
    )
    items = [WorkerResponse.model_validate(w) for w in workers]
    total_pages = (total + page_size - 1) // page_size if total > 0 else 1

    return BaseResponse(
        success=True,
        message="Workers retrieved",
        data=PaginatedResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages
        )
    )

@router.get(
    "/{id}",
    response_model=BaseResponse[WorkerResponse],
    summary="Retrieve worker details by ID"
)
async def get_worker(
    id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    worker = await WorkerService.get_worker(db, current_user.organization_id, id)
    return BaseResponse(
        success=True,
        message="Worker retrieved",
        data=WorkerResponse.model_validate(worker)
    )

@router.patch(
    "/{id}",
    response_model=BaseResponse[WorkerResponse],
    summary="Update worker profile or account status"
)
async def update_worker(
    id: str,
    req: WorkerUpdateRequest,
    current_user: User = Depends(require_roles("ORGANIZATION_ADMIN", "PLATFORM_OPERATOR", "SUPER_ADMIN")),
    db: AsyncSession = Depends(get_db)
):
    updated = await WorkerService.update_worker(db, current_user.organization_id, id, req)
    return BaseResponse(
        success=True,
        message="Worker updated successfully",
        data=WorkerResponse.model_validate(updated)
    )

@router.post(
    "/{id}/consent",
    response_model=BaseResponse[WorkerConsentResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Record or withdraw worker biometric consent (DPDP Act Compliance)"
)
async def record_worker_consent(
    id: str,
    req: WorkerConsentRequest,
    request: Request,
    current_user: User = Depends(require_roles("ORGANIZATION_ADMIN", "PLATFORM_OPERATOR", "SUPER_ADMIN")),
    db: AsyncSession = Depends(get_db)
):
    client_ip = request.client.host if request.client else None
    consent = await WorkerService.record_consent(
        db, current_user.organization_id, id, req, ip_address=client_ip
    )
    return BaseResponse(
        success=True,
        message="Biometric consent recorded successfully",
        data=WorkerConsentResponse.model_validate(consent)
    )

@router.get(
    "/{id}/history",
    response_model=BaseResponse[WorkerHistoryResponse],
    summary="Retrieve complete worker audit and verification history"
)
async def get_worker_history(
    id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    history = await WorkerService.get_worker_history(db, current_user.organization_id, id)
    return BaseResponse(
        success=True,
        message="Worker history retrieved",
        data=history
    )

@router.delete(
    "/{id}",
    response_model=BaseResponse[dict],
    summary="Delete a worker"
)
async def delete_worker(
    id: str,
    current_user: User = Depends(require_roles("ORGANIZATION_ADMIN", "SUPER_ADMIN")),
    db: AsyncSession = Depends(get_db)
):
    await WorkerService.delete_worker(db, current_user.organization_id, id)
    return BaseResponse(
        success=True,
        message="Worker deleted successfully",
        data={"worker_id": id}
    )
