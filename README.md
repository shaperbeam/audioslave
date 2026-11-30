# GIGGUARD 2.0 — Gig Workforce Identity & Fraud Prevention Platform

> **AI-Powered Voice Biometric Verification & Account-Renting Defense for Indian Quick-Commerce and On-Demand Delivery Fleets**

---

## 1. Executive Summary & Problem Statement

Indian gig-economy platforms (such as **Swiggy**, **Zomato**, **Zepto**, and **Urban Company**) employ hundreds of thousands of distributed delivery partners. A pervasive cybersecurity and operational vulnerability is **account renting and proxy-worker fraud**:
1. An individual passes official onboarding, police verification, and Aadhaar background checks.
2. The registered partner rents their account to an unverified third party for a daily fee.
3. The unauthorized proxy works active delivery shifts, compromising customer safety, food hygiene, brand trust, and regulatory compliance.

Traditional periodic selfie checks fail because they are intrusive while driving, easily spoofed with high-resolution printed photos or digital displays, and do not provide continuous identity assurance.

**GIGGUARD 2.0** introduces a lightweight, voice-biometric checkpoint layer operated exclusively during stationary checkpoints (e.g., waiting at dark-store pickup or restaurant counter). By combining **DetectifAI's dual AI models** with custom anti-replay and risk intelligence engines, GIGGUARD detects proxy workers, replayed recordings, and synthetic AI deepfakes within seconds.

---

## 2. Dual-Engine DetectifAI Integration

GIGGUARD integrates with official upstream **DetectifAI** endpoints:

```
+-------------------------------------------------------------------------+
|                              GIGGUARD 2.0                               |
+-------------------------------------------------------------------------+
                                     |
               +---------------------+---------------------+
               |                                           |
               v                                           v
+-------------------------------+         +-------------------------------+
|      DETECTIFAI EIDOS         |         |     DETECTIFAI ALETHEIA       |
|  (Speaker Biometrics Engine)  |         |   (Deepfake Detection Engine) |
+-------------------------------+         +-------------------------------+
| * POST /v1/speakers/enroll    |         | * POST /v1/deepfake/detect    |
| * POST /v1/speakers/verify    |         | * Audio Duration: 4-120s      |
| * 1:1 Voiceprint Verification |         | * Synthetic Probability Score |
| * Detects Proxy Account Rent  |         | * Intercepts AI Voice Clones  |
+-------------------------------+         +-------------------------------+
```

- **DetectifAI Eidos**: Validates whether the speaker is the registered delivery partner enrolled on the account.
- **DetectifAI Aletheia**: Analyzes acoustic features to confirm the submitted audio is a genuine human voice and not an AI voice clone (e.g., ElevenLabs, Speechify).

---

## 3. The Three Independent Engines

1. **Engine A: Identity Verification Engine** (DetectifAI Eidos)
   - Voice enrollment, speaker identifier management, 1:1 speaker verification, and similarity scoring.
2. **Engine B: Voice Authenticity Engine** (DetectifAI Aletheia)
   - Deepfake verdict, synthetic audio score, acoustic artifact detection.
3. **Engine C: Workforce Integrity Engine** (Custom Backend Services)
   - Dynamic 3-word challenge generator ("blue elephant seven"), Whisper-compatible speech-to-text normalizer, SHA-256 anti-replay deduplication, stationary checkpoint scheduler, and calibrated risk engine.

---

## 4. Technology Stack Justification

- **FastAPI (Python 3.12+)**: Asynchronous non-blocking architecture, native OpenAPI/Swagger generation, Pydantic v2 data validation, and sub-millisecond route handling.
- **PostgreSQL & SQLAlchemy (asyncpg)**: Relational integrity with UUID keys, multi-tenant isolation, JSON columns for flexible provider payloads, and AsyncSession connection pooling. (SQLite `aiosqlite` supported for zero-config local development).
- **SoundFile & Librosa**: Audio stream validation, 16kHz PCM WAV header verification, signal-to-noise ratio (SNR) computation, and clipping detection.
- **Redis**: Fast token revocation cache and session expiration management.
- **Pytest & HTTPX**: Comprehensive async test suite across unit, integration, security, and E2E tiers.

---

## 5. Quickstart & Local Setup

### Prerequisites
- Python 3.12+
- `ffmpeg` and `libsndfile` (for audio processing)

### Step 1: Clone & Setup Virtual Environment
```powershell
git clone <repo-url>
cd audioslave
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

### Step 2: Configure Environment
Copy `.env.example` to `.env`:
```powershell
cp .env.example .env
```

### Step 3: Seed Database (4 Orgs, 32 Workers, 10 Scenarios)
```powershell
python scripts/seed/seed_data.py
```

### Step 4: Run the Interactive Demo Scenarios
```powershell
python scripts/demo/run_demo_scenarios.py
```

### Step 5: Start the API Server
```powershell
uvicorn app.main:app --reload --port 8000
```
Visit **[http://localhost:8000/docs](http://localhost:8000/docs)** to test all endpoints via Swagger UI.

---

## 6. Running the Automated Test Suite

GIGGUARD features 47 automated tests covering unit, integration, multi-tenant security, and end-to-end shifts:

```powershell
pytest -v
```

Output:
```
============================== 47 passed in 18.66s ==============================
```

---

## 7. Compliance & Security (India DPDP Act 2023)

- **Mandatory Informed Consent**: Workers must provide explicit biometric consent before voice enrollment.
- **Instant Consent Revocation**: Withdrawing consent immediately revokes voiceprints and halts verification.
- **Zero Raw Audio Storage**: Raw WAV audio files are processed entirely in-memory and discarded immediately after feature extraction.
- **Cryptographic Tenant Isolation**: Complete separation of fleets (Swiggy admins cannot access Zomato or Zepto data).
- **Evidence Over Absolute Proof**: High risk scores trigger calibrated actions (`STEP_UP_SELFIE`, `INVESTIGATE`, `FREEZE_SHIFT`) with human analyst review queues rather than irreversible automatic bans.

---

## 8. Repository Layout

```
audioslave/
├── app/
│   ├── api/v1/             # REST Routers (auth, workers, shifts, verifications, alerts)
│   ├── core/               # Security, JWT, config, exceptions, constants, dependencies
│   ├── database/           # Base, models (28 entities), session factory
│   ├── modules/            # Domain services (audio, challenges, liveness, risk, shifts)
│   └── schemas/            # Pydantic v2 schemas
├── docs/                   # Full documentation suite (ARCHITECTURE, DETECTIFAI, SECURITY, DEMO, API)
├── integrations/
│   ├── detectifai/         # Eidos & Aletheia clients + mock adapter
│   └── speech_to_text/     # Whisper STT adapter & normalizer
├── scripts/
│   ├── demo/               # 10-Scenario interactive terminal demo runner
│   └── seed/               # Multi-tenant database seed generator
├── tests/
│   ├── e2e/                # End-to-end full shift delivery verification
│   ├── integration/        # Checkpoint, platform webhooks, voice enrollment
│   ├── security/           # Tenant isolation, RBAC, consent revocation
│   └── unit/               # Audio validator, risk engine, challenge matcher
├── Dockerfile              # Multi-stage production container
├── docker-compose.yml      # App + PostgreSQL 16 + Redis 7
├── requirements.txt        # Production dependencies
└── DEVELOPMENT_STATUS.md   # Project phase log
```

---

## 9. License

Proprietary — Developed for Hackathon & Commercial Deployment.
