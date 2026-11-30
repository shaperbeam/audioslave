import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import asyncio
import uuid
import hashlib
from datetime import datetime, timezone, timedelta

from app.database.base import engine, async_session_factory, Base
from app.database.models import (
    Organization, User, Role, Worker, WorkerConsent, VoiceEnrollment,
    Shift, Checkpoint, VerificationSession, VoiceChallenge, VerificationAttempt,
    ChallengeTranscription, SpeakerVerificationResult, DeepfakeDetectionResult,
    AudioFingerprint, RiskAssessment, RiskRuleTrigger, FraudAlert, InvestigationCase,
    InvestigationNote, VerificationPolicy
)
from app.core.security import hash_password
from app.core.constants import (
    AccountStatus, EnrollmentStatus, ShiftStatus, CheckpointStatus,
    CheckpointTriggerType, VerificationSessionStatus, AlertCategory,
    AlertSeverity, AlertStatus, InvestigationStatus
)

INDIAN_NAMES = [
    ("Ramesh Kumar", "+919845012301", "Swiggy"),
    ("Sunil Gowda", "+919845012302", "Swiggy"),
    ("Priya Sharma", "+919845012303", "Urban Company"),
    ("Mohammed Farooq", "+919845012304", "Zomato"),
    ("Nagaraj S", "+919845012305", "Swiggy"),
    ("Deepa Nair", "+919845012306", "Urban Company"),
    ("Anil Kumble Rao", "+919845012307", "Zomato"),
    ("Vijay Prasad", "+919845012308", "Zepto"),
    ("Kavitha Murthy", "+919845012309", "Urban Company"),
    ("Suresh Babu", "+919845012310", "Swiggy"),
    ("Arun Kumar V", "+919845012311", "Zepto"),
    ("Meenakshi Sundaram", "+919845012312", "Zomato"),
    ("Ganesh Hegde", "+919845012313", "Swiggy"),
    ("Pooja Patel", "+919845012314", "Urban Company"),
    ("Syed Imran", "+919845012315", "Zepto"),
    ("Manjunath Reddy", "+919845012316", "Swiggy"),
    ("Harish Chandra", "+919845012317", "Zomato"),
    ("Divya Balan", "+919845012318", "Urban Company"),
    ("Chetan Bhagat G", "+919845012319", "Zepto"),
    ("Kiran Maiya", "+919845012320", "Swiggy"),
    ("Shankar Mahadevan B", "+919845012321", "Zomato"),
    ("Rekha Das", "+919845012322", "Urban Company"),
    ("Rajesh Shetty", "+919845012323", "Swiggy"),
    ("Santosh Nayak", "+919845012324", "Zepto"),
    ("Madhavan R", "+919845012325", "Zomato"),
    ("Bhavana Rao", "+919845012326", "Urban Company"),
    ("Venkatesh Prasad", "+919845012327", "Swiggy"),
    ("Naveen Kumar", "+919845012328", "Zepto"),
    ("Asha Bhat", "+919845012329", "Urban Company"),
    ("Darshan Gowda", "+919845012330", "Zomato"),
    ("Basavaraj Bommai N", "+919845012331", "Swiggy"),
    ("Lokesh Kanagaraj", "+919845012332", "Zepto")
]

LOCATIONS = [
    "Meghana Foods Koramangala", "Empire Restaurant Church Street",
    "KFC Indiranagar 100ft Road", "Zepto Dark Store Bellandur",
    "Zepto Dark Store Whitefield", "Urban Company Home Visit HSR",
    "Truffles St Marks Road", "Corner House Jayanagar"
]

async def seed_database():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with async_session_factory() as db:
        now = datetime.now(timezone.utc)

        # 1. Seed Roles
        roles_data = [
            ("SUPER_ADMIN", "Global system administrator"),
            ("ORGANIZATION_ADMIN", "Tenant fleet administrator"),
            ("SECURITY_ANALYST", "Fraud intelligence analyst"),
            ("INVESTIGATOR", "Case investigator"),
            ("PLATFORM_OPERATOR", "Dispatch operations officer")
        ]
        roles_dict = {}
        for role_id, desc in roles_data:
            r = Role(id=role_id, description=desc)
            db.add(r)
            roles_dict[role_id] = r
        await db.flush()

        # 2. Seed 4 Organizations
        orgs = [
            Organization(id="org-swiggy", name="Swiggy Delivery Fleet", slug="swiggy"),
            Organization(id="org-zomato", name="Zomato Express", slug="zomato"),
            Organization(id="org-zepto", name="Zepto Quick Commerce", slug="zepto"),
            Organization(id="org-urbancompany", name="Urban Company Home Services", slug="urbancompany")
        ]
        for org in orgs:
            db.add(org)
            # Default Verification Policy
            db.add(VerificationPolicy(
                organization_id=org.id,
                name=f"{org.name} Safe Policy",
                checkpoint_interval_minutes=120,
                grace_period_minutes=15,
                challenge_ttl_seconds=60,
                max_missed_checkpoints=2
            ))
        await db.flush()

        # 3. Seed Users
        admin_user = User(
            id="user-super-admin",
            organization_id=orgs[0].id,
            email="superadmin@gigguard.internal",
            password_hash=hash_password("SuperSecret123!"),
            full_name="Global Super Admin",
            is_active=True,
            roles=[roles_dict["SUPER_ADMIN"]]
        )
        db.add(admin_user)

        swiggy_admin = User(
            id="user-swiggy-admin",
            organization_id=orgs[0].id,
            email="admin@swiggy.com",
            password_hash=hash_password("Swiggy123!"),
            full_name="Swiggy Fleet Admin",
            is_active=True,
            roles=[roles_dict["ORGANIZATION_ADMIN"]]
        )
        db.add(swiggy_admin)
        await db.flush()

        # 4. Seed 32 Workers across platforms
        worker_records = []
        for i, (name, phone, platform) in enumerate(INDIAN_NAMES, start=101):
            org = next((o for o in orgs if platform.lower() in o.slug), orgs[0])
            ext_id = f"{platform.upper()[:3]}_BLR_{i}"
            w = Worker(
                organization_id=org.id,
                external_worker_id=ext_id,
                name=name,
                phone_number=phone,
                gig_platform=platform,
                account_status=AccountStatus.ACTIVE,
                enrollment_status=EnrollmentStatus.ENROLLED
            )
            db.add(w)
            await db.flush()
            worker_records.append(w)

            # Record Biometric Consent
            db.add(WorkerConsent(
                worker_id=w.id,
                consent_type="VOICE_BIOMETRICS",
                is_granted=True,
                consent_text="Explicit DPDP Act consent for voice biometrics and shift verification.",
                ip_address="106.51.240.10"
            ))

            # Record Voice Enrollment (Eidos)
            spk_hash = hashlib.sha256(w.external_worker_id.encode()).hexdigest()[:12]
            db.add(VoiceEnrollment(
                worker_id=w.id,
                provider="DETECTIFAI_EIDOS",
                provider_speaker_id=f"spk_mock_{spk_hash}",
                audio_duration_seconds=9.8,
                is_active=True,
                provider_metadata={"is_simulated": True, "hub": "Bengaluru"}
            ))

        await db.commit()

        # 5. Pre-stage 10 Demo Scenarios
        # SCENARIO 1: Legitimate Worker (Ramesh Kumar - Swiggy)
        w1 = worker_records[0]
        s1 = Shift(organization_id=w1.organization_id, worker_id=w1.id, status=ShiftStatus.ACTIVE, started_at=now - timedelta(hours=2))
        db.add(s1)
        await db.flush()
        cp1 = Checkpoint(shift_id=s1.id, scheduled_time=now - timedelta(minutes=30), deadline_time=now, status=CheckpointStatus.COMPLETED, location_label="Meghana Foods Koramangala", completed_at=now - timedelta(minutes=25))
        db.add(cp1)
        await db.flush()
        sess1 = VerificationSession(checkpoint_id=cp1.id, worker_id=w1.id, session_token="sess_demo_legit_001", status=VerificationSessionStatus.COMPLETED, expires_at=now + timedelta(minutes=15))
        db.add(sess1)
        await db.flush()
        att1 = VerificationAttempt(session_id=sess1.id, duration_seconds=5.2, overall_status="PASSED")
        db.add(att1)
        await db.flush()
        db.add(ChallengeTranscription(attempt_id=att1.id, transcribed_text="blue elephant seven", normalized_text="blue elephant 7", match_confidence=0.98, word_error_rate=0.0, is_match=True))
        db.add(SpeakerVerificationResult(attempt_id=att1.id, provider_speaker_id="spk_mock_swi_101", provider_verdict="MATCH", provider_score=0.94, is_simulated=True))
        db.add(DeepfakeDetectionResult(attempt_id=att1.id, provider_verdict="REAL", synthetic_score=0.02, is_simulated=True))
        db.add(AudioFingerprint(attempt_id=att1.id, sha256_hash="hash_clean_sample_001", is_duplicate=False))
        r1 = RiskAssessment(attempt_id=att1.id, risk_score=5, risk_category="LOW", recommended_action="ALLOW")
        db.add(r1)

        # SCENARIO 2: Proxy Speaker Mismatch (Sunil Gowda - Account Renting Detected)
        w2 = worker_records[1]
        s2 = Shift(organization_id=w2.organization_id, worker_id=w2.id, status=ShiftStatus.ACTIVE, started_at=now - timedelta(hours=1))
        db.add(s2)
        await db.flush()
        cp2 = Checkpoint(shift_id=s2.id, scheduled_time=now - timedelta(minutes=10), deadline_time=now + timedelta(minutes=5), status=CheckpointStatus.PENDING, location_label="Empire Restaurant")
        db.add(cp2)
        await db.flush()
        sess2 = VerificationSession(checkpoint_id=cp2.id, worker_id=w2.id, session_token="sess_demo_proxy_002", status=VerificationSessionStatus.FAILED, expires_at=now + timedelta(minutes=1))
        db.add(sess2)
        await db.flush()
        att2 = VerificationAttempt(session_id=sess2.id, duration_seconds=5.2, overall_status="SPEAKER_MISMATCH")
        db.add(att2)
        await db.flush()
        db.add(ChallengeTranscription(attempt_id=att2.id, transcribed_text="blue elephant seven", normalized_text="blue elephant 7", match_confidence=0.96, word_error_rate=0.0, is_match=True))
        db.add(SpeakerVerificationResult(attempt_id=att2.id, provider_speaker_id="spk_mock_proxy", provider_verdict="NO_MATCH", provider_score=0.18, is_simulated=True))
        db.add(DeepfakeDetectionResult(attempt_id=att2.id, provider_verdict="REAL", synthetic_score=0.03, is_simulated=True))
        db.add(AudioFingerprint(attempt_id=att2.id, sha256_hash="hash_proxy_sample_002", is_duplicate=False))
        r2 = RiskAssessment(attempt_id=att2.id, risk_score=90, risk_category="CRITICAL", recommended_action="FREEZE_SHIFT")
        db.add(r2)
        await db.flush()
        db.add(RiskRuleTrigger(assessment_id=r2.id, rule_code="RULE_SPEAKER_MISMATCH", weight=70, description="Voice mismatch detected against enrolled voiceprint."))
        db.add(RiskRuleTrigger(assessment_id=r2.id, rule_code="RULE_HIGH_CONFIDENCE_PROXY", weight=20, description="Speaker similarity below 0.35 threshold."))
        db.add(FraudAlert(
            organization_id=w2.organization_id,
            worker_id=w2.id,
            shift_id=s2.id,
            risk_assessment_id=r2.id,
            category=AlertCategory.SPEAKER_MISMATCH,
            severity=AlertSeverity.CRITICAL,
            status=AlertStatus.OPEN,
            title="Proxy Account Rental Alert",
            description="Unauthorized third-party speaker detected operating shift.",
            evidence_payload={"speaker_match": 0.18}
        ))

        # SCENARIO 3: Deepfake Audio Detected (Priya Sharma - Urban Company Home Visit)
        w3 = worker_records[2]
        s3 = Shift(organization_id=w3.organization_id, worker_id=w3.id, status=ShiftStatus.ACTIVE, started_at=now - timedelta(hours=3))
        db.add(s3)
        await db.flush()
        sess3 = VerificationSession(worker_id=w3.id, session_token="sess_demo_deepfake_003", status=VerificationSessionStatus.FAILED, expires_at=now + timedelta(minutes=1))
        db.add(sess3)
        await db.flush()
        att3 = VerificationAttempt(session_id=sess3.id, duration_seconds=6.0, overall_status="SUSPICIOUS_SYNTHETIC")
        db.add(att3)
        await db.flush()
        db.add(ChallengeTranscription(attempt_id=att3.id, transcribed_text="green mango four", normalized_text="green mango 4", match_confidence=0.95, word_error_rate=0.0, is_match=True))
        db.add(SpeakerVerificationResult(attempt_id=att3.id, provider_speaker_id="spk_mock_target", provider_verdict="MATCH", provider_score=0.91, is_simulated=True))
        db.add(DeepfakeDetectionResult(attempt_id=att3.id, provider_verdict="FAKE", synthetic_score=0.97, is_simulated=True))
        db.add(AudioFingerprint(attempt_id=att3.id, sha256_hash="hash_synthetic_003", is_duplicate=False))
        r3 = RiskAssessment(attempt_id=att3.id, risk_score=95, risk_category="CRITICAL", recommended_action="FREEZE_SHIFT")
        db.add(r3)
        await db.flush()
        db.add(RiskRuleTrigger(assessment_id=r3.id, rule_code="RULE_DEEPFAKE_SYNTHETIC", weight=80, description="Aletheia flagged synthetic speech."))
        db.add(RiskRuleTrigger(assessment_id=r3.id, rule_code="RULE_SYNTHETIC_SPEECH", weight=15, description="High confidence AI voice cloning attempt."))
        db.add(FraudAlert(
            organization_id=w3.organization_id,
            worker_id=w3.id,
            shift_id=s3.id,
            risk_assessment_id=r3.id,
            category=AlertCategory.DEEPFAKE_INDICATION,
            severity=AlertSeverity.CRITICAL,
            status=AlertStatus.OPEN,
            title="AI Voice Clone / Deepfake Detected",
            description="Synthetic voice generation detected during home service partner check-in.",
            evidence_payload={"synthetic_score": 0.97}
        ))

        # SCENARIO 4: Replayed Audio Recording (Mohammed Farooq - Zomato)
        w4 = worker_records[3]
        s4 = Shift(organization_id=w4.organization_id, worker_id=w4.id, status=ShiftStatus.ACTIVE, started_at=now - timedelta(hours=1))
        db.add(s4)
        await db.flush()
        sess4 = VerificationSession(worker_id=w4.id, session_token="sess_demo_replay_004", status=VerificationSessionStatus.FAILED, expires_at=now + timedelta(minutes=1))
        db.add(sess4)
        await db.flush()
        att4 = VerificationAttempt(session_id=sess4.id, duration_seconds=5.0, overall_status="REPLAY_DETECTED")
        db.add(att4)
        await db.flush()
        db.add(ChallengeTranscription(attempt_id=att4.id, transcribed_text="silver mountain eight", normalized_text="silver mountain 8", match_confidence=0.94, word_error_rate=0.0, is_match=True))
        db.add(SpeakerVerificationResult(attempt_id=att4.id, provider_speaker_id="spk_mock_farooq", provider_verdict="MATCH", provider_score=0.92, is_simulated=True))
        db.add(DeepfakeDetectionResult(attempt_id=att4.id, provider_verdict="REAL", synthetic_score=0.04, is_simulated=True))
        db.add(AudioFingerprint(attempt_id=att4.id, sha256_hash="hash_duplicate_replayed_audio", is_duplicate=True))
        r4 = RiskAssessment(attempt_id=att4.id, risk_score=90, risk_category="CRITICAL", recommended_action="FREEZE_SHIFT")
        db.add(r4)
        await db.flush()
        db.add(RiskRuleTrigger(assessment_id=r4.id, rule_code="RULE_REPLAY_DUPLICATE_AUDIO_HASH", weight=80, description="Exact duplicate audio hash detected across sessions."))
        db.add(FraudAlert(
            organization_id=w4.organization_id,
            worker_id=w4.id,
            shift_id=s4.id,
            risk_assessment_id=r4.id,
            category=AlertCategory.REPLAY_SUSPICION,
            severity=AlertSeverity.CRITICAL,
            status=AlertStatus.OPEN,
            title="Audio Replay Attack Intercepted",
            description="Pre-recorded WhatsApp voice clip replayed during verification checkpoint.",
            evidence_payload={"replay_probability": 0.99}
        ))

        # SCENARIO 5: Incorrect Challenge Response (Nagaraj S - Swiggy)
        w5 = worker_records[4]
        s5 = Shift(organization_id=w5.organization_id, worker_id=w5.id, status=ShiftStatus.ACTIVE, started_at=now - timedelta(hours=1))
        db.add(s5)
        await db.flush()
        sess5 = VerificationSession(worker_id=w5.id, session_token="sess_demo_stt_005", status=VerificationSessionStatus.FAILED, expires_at=now + timedelta(minutes=1))
        db.add(sess5)
        await db.flush()
        att5 = VerificationAttempt(session_id=sess5.id, duration_seconds=4.8, overall_status="CHALLENGE_FAILED")
        db.add(att5)
        await db.flush()
        db.add(ChallengeTranscription(attempt_id=att5.id, transcribed_text="traffic loud hello", normalized_text="traffic loud hello", match_confidence=0.15, word_error_rate=0.88, is_match=False))
        db.add(SpeakerVerificationResult(attempt_id=att5.id, provider_speaker_id="spk_mock_nagaraj", provider_verdict="INCONCLUSIVE", provider_score=0.0, is_simulated=True))
        db.add(DeepfakeDetectionResult(attempt_id=att5.id, provider_verdict="REAL", synthetic_score=0.02, is_simulated=True))
        db.add(AudioFingerprint(attempt_id=att5.id, sha256_hash="hash_mismatch_audio_005", is_duplicate=False))
        r5 = RiskAssessment(attempt_id=att5.id, risk_score=45, risk_category="MEDIUM", recommended_action="STEP_UP_SELFIE")
        db.add(r5)
        await db.flush()
        db.add(RiskRuleTrigger(assessment_id=r5.id, rule_code="RULE_CHALLENGE_PHRASE_FAILED", weight=45, description="Worker spoken phrase did not match required challenge."))

        # SCENARIO 6: Repeated Failed Verifications (Ananya Rao - Zepto)
        w6 = worker_records[5]
        s6 = Shift(organization_id=w6.organization_id, worker_id=w6.id, status=ShiftStatus.ACTIVE, started_at=now - timedelta(hours=2))
        db.add(s6)
        await db.flush()
        sess6 = VerificationSession(worker_id=w6.id, session_token="sess_demo_repeated_006", status=VerificationSessionStatus.FAILED, expires_at=now + timedelta(minutes=1))
        db.add(sess6)
        await db.flush()
        att6 = VerificationAttempt(session_id=sess6.id, duration_seconds=5.1, overall_status="FAILED")
        db.add(att6)
        await db.flush()
        db.add(ChallengeTranscription(attempt_id=att6.id, transcribed_text="gold tiger nine", normalized_text="gold tiger 9", match_confidence=0.95, word_error_rate=0.0, is_match=True))
        db.add(SpeakerVerificationResult(attempt_id=att6.id, provider_speaker_id="spk_mock_ananya", provider_verdict="NO_MATCH", provider_score=0.22, is_simulated=True))
        db.add(DeepfakeDetectionResult(attempt_id=att6.id, provider_verdict="REAL", synthetic_score=0.03, is_simulated=True))
        db.add(AudioFingerprint(attempt_id=att6.id, sha256_hash="hash_repeated_fail_006", is_duplicate=False))
        r6 = RiskAssessment(attempt_id=att6.id, risk_score=75, risk_category="HIGH", recommended_action="INVESTIGATE")
        db.add(r6)
        await db.flush()
        db.add(RiskRuleTrigger(assessment_id=r6.id, rule_code="RULE_CONSECUTIVE_CHECKPOINT_FAILURES", weight=50, description="Multiple consecutive checkpoint verification failures in single shift."))
        db.add(RiskRuleTrigger(assessment_id=r6.id, rule_code="RULE_SPEAKER_MISMATCH", weight=25, description="Biometric mismatch detected."))
        db.add(FraudAlert(
            organization_id=w6.organization_id,
            worker_id=w6.id,
            shift_id=s6.id,
            risk_assessment_id=r6.id,
            category=AlertCategory.MULTIPLE_FAILED_VERIFICATIONS,
            severity=AlertSeverity.HIGH,
            status=AlertStatus.OPEN,
            title="Consecutive Biometric Checkpoint Failures",
            description="Worker failed 3 consecutive biometric verification attempts.",
            evidence_payload={"failed_attempts": 3}
        ))

        # SCENARIO 7: Missed Stationary Checkpoints (Vijay Prasad - Zepto Whitefield Dark Store)
        w7 = worker_records[6]
        s7 = Shift(organization_id=w7.organization_id, worker_id=w7.id, status=ShiftStatus.ACTIVE, started_at=now - timedelta(hours=5))
        db.add(s7)
        await db.flush()
        cp7 = Checkpoint(shift_id=s7.id, scheduled_time=now - timedelta(hours=2), deadline_time=now - timedelta(hours=1, minutes=45), status=CheckpointStatus.MISSED, location_label="Zepto Dark Store Whitefield")
        db.add(cp7)
        await db.flush()
        sess7 = VerificationSession(checkpoint_id=cp7.id, worker_id=w7.id, session_token="sess_demo_missed_007", status=VerificationSessionStatus.EXPIRED, expires_at=now - timedelta(hours=1, minutes=45))
        db.add(sess7)
        await db.flush()
        att7 = VerificationAttempt(session_id=sess7.id, duration_seconds=0.0, overall_status="MISSED_CHECKPOINT")
        db.add(att7)
        await db.flush()
        r7 = RiskAssessment(attempt_id=att7.id, risk_score=40, risk_category="MEDIUM", recommended_action="STEP_UP_SELFIE")
        db.add(r7)
        await db.flush()
        db.add(RiskRuleTrigger(assessment_id=r7.id, rule_code="RULE_MISSED_STATIONARY_CHECKPOINT", weight=40, description="Driver failed to complete verification checkpoint during stationary pickup."))

        # SCENARIO 8: Biometric Provider Degraded / Fallback Mode (Kavitha Mohan - Urban Company)
        w8 = worker_records[7]
        s8 = Shift(organization_id=w8.organization_id, worker_id=w8.id, status=ShiftStatus.ACTIVE, started_at=now - timedelta(hours=2))
        db.add(s8)
        await db.flush()
        sess8 = VerificationSession(worker_id=w8.id, session_token="sess_demo_fallback_008", status=VerificationSessionStatus.COMPLETED, expires_at=now + timedelta(minutes=10))
        db.add(sess8)
        await db.flush()
        att8 = VerificationAttempt(session_id=sess8.id, duration_seconds=5.5, overall_status="FALLBACK_COMPLETED")
        db.add(att8)
        await db.flush()
        db.add(ChallengeTranscription(attempt_id=att8.id, transcribed_text="copper river one", normalized_text="copper river 1", match_confidence=0.97, word_error_rate=0.0, is_match=True))
        db.add(SpeakerVerificationResult(attempt_id=att8.id, provider_speaker_id="spk_mock_kavitha", provider_verdict="INCONCLUSIVE", provider_score=0.50, is_simulated=True))
        db.add(DeepfakeDetectionResult(attempt_id=att8.id, provider_verdict="REAL", synthetic_score=0.05, is_simulated=True))
        db.add(AudioFingerprint(attempt_id=att8.id, sha256_hash="hash_fallback_audio_008", is_duplicate=False))
        r8 = RiskAssessment(attempt_id=att8.id, risk_score=50, risk_category="MEDIUM", recommended_action="INVESTIGATE")
        db.add(r8)
        await db.flush()
        db.add(RiskRuleTrigger(assessment_id=r8.id, rule_code="RULE_PROVIDER_DEGRADED_FALLBACK", weight=50, description="Upstream provider timeout safely routed through mock fallback mode."))

        # SCENARIO 9: Distorted Audio / Severe Microphone Clipping (Deepak S - Zomato)
        w9 = worker_records[8]
        s9 = Shift(organization_id=w9.organization_id, worker_id=w9.id, status=ShiftStatus.ACTIVE, started_at=now - timedelta(hours=1))
        db.add(s9)
        await db.flush()
        sess9 = VerificationSession(worker_id=w9.id, session_token="sess_demo_clipping_009", status=VerificationSessionStatus.FAILED, expires_at=now + timedelta(minutes=5))
        db.add(sess9)
        await db.flush()
        att9 = VerificationAttempt(session_id=sess9.id, duration_seconds=4.5, overall_status="POOR_AUDIO_QUALITY")
        db.add(att9)
        await db.flush()
        db.add(ChallengeTranscription(attempt_id=att9.id, transcribed_text="loud wind distortion", normalized_text="loud wind distortion", match_confidence=0.35, word_error_rate=0.75, is_match=False))
        db.add(SpeakerVerificationResult(attempt_id=att9.id, provider_speaker_id="spk_mock_deepak", provider_verdict="INCONCLUSIVE", provider_score=0.45, is_simulated=True))
        db.add(DeepfakeDetectionResult(attempt_id=att9.id, provider_verdict="REAL", synthetic_score=0.08, is_simulated=True))
        db.add(AudioFingerprint(attempt_id=att9.id, sha256_hash="hash_distorted_audio_009", is_duplicate=False))
        r9 = RiskAssessment(attempt_id=att9.id, risk_score=40, risk_category="MEDIUM", recommended_action="STEP_UP_SELFIE")
        db.add(r9)
        await db.flush()
        db.add(RiskRuleTrigger(assessment_id=r9.id, rule_code="RULE_AUDIO_CLIPPING_NOISE", weight=40, description="Severe acoustic noise or microphone clipping detected."))

        # SCENARIO 10: Multi-Shift Fraud Ring Escalation (Suresh Babu - Swiggy Indiranagar)
        w10 = worker_records[9]
        s10 = Shift(organization_id=w10.organization_id, worker_id=w10.id, status=ShiftStatus.ACTIVE, started_at=now - timedelta(hours=4))
        db.add(s10)
        await db.flush()
        sess10 = VerificationSession(worker_id=w10.id, session_token="sess_demo_ring_010", status=VerificationSessionStatus.FAILED, expires_at=now + timedelta(minutes=1))
        db.add(sess10)
        await db.flush()
        att10 = VerificationAttempt(session_id=sess10.id, duration_seconds=5.4, overall_status="FRAUD_RING_CORRELATION")
        db.add(att10)
        await db.flush()
        db.add(ChallengeTranscription(attempt_id=att10.id, transcribed_text="crimson falcon two", normalized_text="crimson falcon 2", match_confidence=0.96, word_error_rate=0.0, is_match=True))
        db.add(SpeakerVerificationResult(attempt_id=att10.id, provider_speaker_id="spk_mock_proxy_syndicate", provider_verdict="NO_MATCH", provider_score=0.12, is_simulated=True))
        db.add(DeepfakeDetectionResult(attempt_id=att10.id, provider_verdict="REAL", synthetic_score=0.02, is_simulated=True))
        db.add(AudioFingerprint(attempt_id=att10.id, sha256_hash="hash_syndicate_cluster_010", is_duplicate=True))
        r10 = RiskAssessment(attempt_id=att10.id, risk_score=95, risk_category="CRITICAL", recommended_action="FREEZE_SHIFT")
        db.add(r10)
        await db.flush()
        db.add(RiskRuleTrigger(assessment_id=r10.id, rule_code="RULE_SYNDICATE_SPEAKER_CLUSTERING", weight=60, description="Speaker voice matched an unauthorized syndicate voice fingerprint."))
        db.add(RiskRuleTrigger(assessment_id=r10.id, rule_code="RULE_MULTI_SHIFT_PROXY_ESCALATION", weight=35, description="Worker account rented out across multiple consecutive shifts."))
        alert10 = FraudAlert(
            organization_id=w10.organization_id,
            worker_id=w10.id,
            shift_id=s10.id,
            risk_assessment_id=r10.id,
            category=AlertCategory.SPEAKER_MISMATCH,
            severity=AlertSeverity.CRITICAL,
            status=AlertStatus.OPEN,
            title="Multi-Shift Fraud Syndicate Detected",
            description="Syndicate voiceprint matches proxy active on 3 other delivery accounts.",
            evidence_payload={"syndicate_cluster_id": "SYN-BLR-09"}
        )
        db.add(alert10)
        await db.flush()
        db.add(InvestigationCase(
            alert_id=alert10.id,
            status=InvestigationStatus.UNDER_REVIEW,
            summary="Automated escalation triggered by GIGGUARD multi-shift voice correlation engine: syndicate cluster SYN-BLR-09."
        ))

        await db.commit()

    print("Database successfully seeded with 4 Organizations, 32 Indian Gig Workers, Shifts, and 10 Pre-Staged Scenarios.")

if __name__ == "__main__":
    asyncio.run(seed_database())
