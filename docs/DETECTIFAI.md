# DetectifAI Integration Guide

## 1. Overview

GIGGUARD integrates with **DetectifAI**, an enterprise-grade AI audio security platform providing speaker biometrics and deepfake detection. DetectifAI powers the core biometric engines of GIGGUARD:

| Model | Capability | Primary Purpose in GIGGUARD |
| :--- | :--- | :--- |
| **Eidos** | 1:1 Voice Biometric Speaker Verification | Ensures the person currently speaking matches the enrolled worker identity. |
| **Aletheia** | Multimodal Audio Deepfake & Synthetic Speech Detection | Detects AI voice cloning, text-to-speech (TTS), and audio manipulation. |

Official Documentation: [https://platform.detectif.ai/docs](https://platform.detectif.ai/docs)  
Speaker Verification: [https://platform.detectif.ai/docs/speaker-verification/](https://platform.detectif.ai/docs/speaker-verification/)

---

## 2. API Endpoints & Contract Specifications

### A. Eidos Voice Enrollment
- **Endpoint**: `POST https://platform.detectif.ai/v1/speakers/enroll`
- **Headers**:
  ```http
  Authorization: Bearer <DETECTIF_API_KEY>
  Content-Type: multipart/form-data
  ```
- **Form Data**:
  - `audio`: Validated 16kHz PCM WAV file (Duration: 4.0 to 120.0 seconds).
  - `external_speaker_id`: Internal worker UUID or external delivery partner identifier.
- **Provider Response**:
  ```json
  {
    "speaker_id": "spk_9f82a17b0c3d4e",
    "status": "ENROLLED",
    "audio_duration_seconds": 6.5,
    "quality_metrics": {
      "snr_db": 28.4,
      "speech_ratio": 0.92
    }
  }
  ```

### B. Eidos Speaker Verification
- **Endpoint**: `POST https://platform.detectif.ai/v1/speakers/verify`
- **Headers**:
  ```http
  Authorization: Bearer <DETECTIF_API_KEY>
  Content-Type: multipart/form-data
  ```
- **Form Data**:
  - `audio`: Verification 16kHz PCM WAV file.
  - `speaker_id`: Registered provider speaker ID (`spk_...`).
- **Provider Response**:
  ```json
  {
    "verdict": "MATCH",
    "similarity_score": 0.94,
    "threshold": 0.65,
    "matched": true,
    "request_id": "req_eidos_8819203"
  }
  ```

### C. Aletheia Deepfake Detection
- **Endpoint**: `POST https://platform.detectif.ai/v1/deepfake/detect`
- **Headers**:
  ```http
  Authorization: Bearer <DETECTIF_API_KEY>
  Content-Type: multipart/form-data
  ```
- **Form Data**:
  - `audio`: Audio clip for synthetic voice analysis (4.0 to 120.0 seconds).
- **Provider Response**:
  ```json
  {
    "verdict": "REAL",
    "synthetic_score": 0.02,
    "request_id": "req_aletheia_3049182",
    "model_version": "aletheia-v2.1"
  }
  ```

---

## 3. Provider Architecture (`integrations/detectifai/`)

```
integrations/detectifai/
├── __init__.py           # Package exports
├── client.py             # Official HTTP client (httpx async with retries)
└── mock.py               # Local testing & offline mock adapter
```

### Key Implementation Features:
- **Asynchronous Execution**: All calls use `httpx.AsyncClient` with non-blocking I/O.
- **Concurrent Biometrics**: Eidos speaker verification and Aletheia deepfake detection are executed concurrently using `asyncio.gather()`, reducing end-to-end verification latency to under 1.2 seconds.
- **Exponential Backoff**: Up to 3 retries on network blips or `5xx` provider errors with jittered backoff.
- **Clear Simulation Transparency**: All mock responses are tagged with `is_simulated = True` in database records, ensuring simulated results are never confused with production verification.

---

## 4. Configuration

Set the following variables in `.env` to connect to production DetectifAI:

```env
# Enable production DetectifAI
USE_MOCK_DETECTIFAI=false
DETECTIF_API_KEY=your_production_api_key_here
DETECTIF_BASE_URL=https://platform.detectif.ai

# Calibrated Thresholds
EIDOS_SIMILARITY_THRESHOLD=0.65
ALETHEIA_DEEPFAKE_THRESHOLD=0.50
```
