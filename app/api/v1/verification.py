from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.base import get_db
from app.database.models import User
from app.schemas.verification import (
    ChallengeRequest, ChallengeResponse, VerificationDetailResponse
)
from app.schemas.common import BaseResponse
from app.modules.verification.service import VerificationService
from app.core.dependencies import get_current_user
from app.core.exceptions import ValidationError
from integrations.detectifai.client import DetectifAIError

router = APIRouter(tags=["Verification Pipeline"])

@router.post(
    "/verification/challenge",
    response_model=BaseResponse[ChallengeResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Generate a dynamic verification challenge for an enrolled worker"
)
async def generate_challenge(
    req: ChallengeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    challenge = await VerificationService.create_verification_challenge(
        db, current_user.organization_id, req
    )
    return BaseResponse(
        success=True,
        message="Verification challenge generated",
        data=challenge
    )

@router.post(
    "/verification/submit",
    response_model=BaseResponse[VerificationDetailResponse],
    summary="Submit recorded challenge WAV for speech-to-text, Eidos, and Aletheia verification"
)
async def submit_verification(
    session_token: str = Form(..., description="Active session token received from /verification/challenge"),
    file: UploadFile = File(..., description="WAV recording (4-120s) of worker speaking the challenge phrase"),
    client_transcript: Optional[str] = Form(None, description="Optional live transcript captured by browser SpeechRecognition"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    audio_bytes = await file.read()
    try:
        result = await VerificationService.submit_verification_audio(
            db,
            session_token=session_token,
            audio_bytes=audio_bytes,
            filename=file.filename or "verification.wav",
            client_transcript=client_transcript
        )
        return BaseResponse(
            success=True,
            message="Verification evaluated",
            data=result
        )
    except DetectifAIError as e:
        err_msg = str(e)
        if "insufficient_speech" in err_msg or "at least 2 seconds" in err_msg:
            raise ValidationError(
                "Voice sample too short (< 2.0s of detected speech). "
                "DetectifAI Eidos requires at least 2.0 seconds of speech. "
                "Please speak the phrase slowly and clearly, or repeat it once (e.g. 3-4s total)."
            )
        raise

@router.get(
    "/verification/{id}",
    response_model=BaseResponse[VerificationDetailResponse],
    summary="Get granular verification attempt details and multi-model evidence"
)
async def get_verification(
    id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    details = await VerificationService.get_verification_details(
        db, current_user.organization_id, id
    )
    return BaseResponse(
        success=True,
        message="Verification details retrieved",
        data=details
    )

@router.get(
    "/workers/{id}/verifications",
    response_model=BaseResponse[List[VerificationDetailResponse]],
    summary="List all verification attempts for a specific worker"
)
async def list_worker_verifications(
    id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    verifications = await VerificationService.list_worker_verifications(
        db, current_user.organization_id, id
    )
    return BaseResponse(
        success=True,
        message="Worker verifications retrieved",
        data=verifications
    )
