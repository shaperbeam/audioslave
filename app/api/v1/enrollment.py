from fastapi import APIRouter, Depends, UploadFile, File, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.base import get_db
from app.database.models import User
from app.schemas.enrollment import VoiceEnrollmentResponse
from app.schemas.common import BaseResponse
from app.modules.enrollment.service import EnrollmentService
from app.core.dependencies import get_current_user, require_roles

router = APIRouter(prefix="/workers", tags=["Voice Enrollment"])

@router.post(
    "/{id}/voice-enrollment",
    response_model=BaseResponse[VoiceEnrollmentResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Enroll worker voiceprint using DetectifAI Eidos"
)
async def enroll_voice(
    id: str,
    file: UploadFile = File(..., description="10-15s clean WAV recording of worker's consent statement"),
    current_user: User = Depends(require_roles("ORGANIZATION_ADMIN", "PLATFORM_OPERATOR", "SUPER_ADMIN")),
    db: AsyncSession = Depends(get_db)
):
    audio_bytes = await file.read()
    enrollment = await EnrollmentService.enroll_worker_voice(
        db,
        current_user.organization_id,
        id,
        audio_bytes=audio_bytes,
        filename=file.filename or "enrollment.wav"
    )
    return BaseResponse(
        success=True,
        message="Voice biometric enrollment completed via DetectifAI Eidos",
        data=enrollment
    )

@router.get(
    "/{id}/voice-enrollment",
    response_model=BaseResponse[VoiceEnrollmentResponse],
    summary="Get active voice enrollment details and speaker ID"
)
async def get_voice_enrollment(
    id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    enrollment = await EnrollmentService.get_active_enrollment(
        db, current_user.organization_id, id
    )
    return BaseResponse(
        success=True,
        message="Active voice enrollment retrieved",
        data=enrollment
    )
