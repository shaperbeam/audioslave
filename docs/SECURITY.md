# GIGGUARD 2.0 — Security & Compliance Architecture

## 1. Regulatory Compliance (India DPDP Act 2023)

Voice recordings constitute **sensitive biometric personal data** under the Digital Personal Data Protection Act (DPDP Act, 2023) of India. GIGGUARD implements privacy-by-design principles:

### A. Explicit Biometric Consent
- Before voice enrollment, every worker must provide affirmative, informed consent.
- Consent records capture:
  - Timestamp (UTC)
  - Legal consent notice text
  - Client IP address and consent mechanism
- Enrolling a worker without active consent is strictly rejected with `403 Forbidden`.

### B. Right to Withdraw Consent
- Workers can withdraw consent at any time via `DELETE /api/v1/workers/{id}/consent`.
- Upon withdrawal:
  - The worker's `enrollment_status` is immediately updated to `REVOKED`.
  - The active `VoiceEnrollment` record is deactivated.
  - Any subsequent verification attempts are rejected.

### C. Data Minimization & Ephemeral Audio Handling
- **No Permanent Raw Audio Storage**: GIGGUARD does **not** persist submitted voice WAV files to disk or object storage.
- Audio files are processed in-memory:
  1. WAV header and duration validation.
  2. Cryptographic SHA-256 hash generation for duplicate detection.
  3. Feature extraction and provider API transmission over TLS 1.3.
  4. Memory buffer garbage-collected immediately following verification.

---

## 2. Multi-Tenant Isolation & Role-Based Access Control (RBAC)

### A. Cryptographic Tenant Isolation
- Every database entity (Workers, Shifts, Checkpoints, Alerts, Investigations) is strictly bound to an `organization_id`.
- Tenant boundaries are enforced in the API dependency layer (`get_current_user` and `require_roles`).
- Any attempt by an administrator of one platform (e.g., Swiggy) to access or modify resources belonging to another platform (e.g., Zomato) is intercepted and rejected with `403 Forbidden`.

### B. RBAC Matrix

| Role | Worker Management | Checkpoints & Shifts | Biometric Verification | Alert Review | Policy Admin |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **SUPER_ADMIN** | Full | Full | Full | Full | Full |
| **ORGANIZATION_ADMIN** | Tenant Only | Tenant Only | Tenant Only | Tenant Only | Tenant Only |
| **SECURITY_ANALYST** | Read | Read | Read | Full | Read |
| **INVESTIGATOR** | Read | Read | Read | Read / Update Notes | Read |
| **PLATFORM_OPERATOR** | Read | Dispatch Trigger | Read | Read | None |

---

## 3. Anti-Replay & Liveness Defenses

| Attack Vector | Defense Mechanism | Outcome |
| :--- | :--- | :--- |
| **WhatsApp Voice Note Replay** | Dynamic 3-word randomized challenge with 120s TTL. Spoken phrase must match dynamic challenge. | Checkpoint halted at STT stage (`CHALLENGE_FAILED`). |
| **Re-used Verification Audio** | Cryptographic SHA-256 audio deduplication table across all platform sessions. | Immediate flag (`RULE_REPLAY_DUPLICATE_AUDIO_HASH`), action: `FREEZE_SHIFT`. |
| **AI Voice Clone / Deepfake** | DetectifAI Aletheia deepfake detection pipeline analyzing acoustic synthesis artifacts. | Immediate flag (`RULE_DEEPFAKE_SYNTHETIC`), action: `FREEZE_SHIFT`. |
| **Account Renting / Proxy Worker** | DetectifAI Eidos 1:1 speaker verification comparing voice against enrolled voiceprint. | Biometric mismatch (`RULE_SPEAKER_MISMATCH`), action: `FREEZE_SHIFT`. |
| **Moving Vehicle Distraction** | Stationary checkpoint safety check (`stationary_confirmed == True`). | Prevents dangerous driving verifications. |
