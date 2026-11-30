import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import asyncio
from sqlalchemy import delete
from app.database.base import async_session_factory
from app.database.models import (
    Worker, WorkerConsent, VoiceEnrollment, Shift, Checkpoint,
    VerificationSession, VoiceChallenge, VerificationAttempt,
    ChallengeTranscription, SpeakerVerificationResult, DeepfakeDetectionResult,
    LivenessResult, AudioFingerprint, RiskAssessment, RiskRuleTrigger,
    FraudAlert, InvestigationCase, InvestigationNote, PlatformEvent, AuditLog
)

async def clear_all_test_workers():
    async with async_session_factory() as db:
        print("Cleaning all test workers, verifications, alerts, and shifts...")
        
        # Delete dependent tables in order
        await db.execute(delete(InvestigationNote))
        await db.execute(delete(InvestigationCase))
        await db.execute(delete(FraudAlert))
        await db.execute(delete(RiskRuleTrigger))
        await db.execute(delete(RiskAssessment))
        await db.execute(delete(AudioFingerprint))
        await db.execute(delete(LivenessResult))
        await db.execute(delete(DeepfakeDetectionResult))
        await db.execute(delete(SpeakerVerificationResult))
        await db.execute(delete(ChallengeTranscription))
        await db.execute(delete(VerificationAttempt))
        await db.execute(delete(VoiceChallenge))
        await db.execute(delete(VerificationSession))
        await db.execute(delete(Checkpoint))
        await db.execute(delete(Shift))
        await db.execute(delete(VoiceEnrollment))
        await db.execute(delete(WorkerConsent))
        await db.execute(delete(PlatformEvent))
        await db.execute(delete(AuditLog))
        await db.execute(delete(Worker))
        
        await db.commit()
        print("All test workers, sessions, and fraud cases deleted successfully! Organizations and admin accounts preserved.")

if __name__ == "__main__":
    asyncio.run(clear_all_test_workers())
