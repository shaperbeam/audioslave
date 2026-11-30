# GIGGUARD 2.0 — REST API Specification

Base URL: `http://localhost:8000/api/v1`  
Interactive OpenAPI Explorer: `http://localhost:8000/docs`

---

## 1. Authentication (`/auth`)

### `POST /auth/login`
Authenticate admin or analyst user and receive JWT access and refresh tokens.
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@swiggy.com", "password": "Password123!"}'
```

---

## 2. Worker Lifecycle & DPDP Consent (`/workers`)

### `POST /workers`
Register a new gig worker under the caller's organization.
```bash
curl -X POST http://localhost:8000/api/v1/workers \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "external_worker_id": "SWI_BLR_101",
    "name": "Ramesh Kumar",
    "phone_number": "+919845012301",
    "gig_platform": "Swiggy"
  }'
```

### `POST /workers/{id}/consent`
Record explicit consent for biometric voice processing under India DPDP Act.
```bash
curl -X POST http://localhost:8000/api/v1/workers/{worker_id}/consent \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "consent_type": "VOICE_BIOMETRICS",
    "is_granted": true,
    "consent_text": "I consent to voice biometric processing for identity verification."
  }'
```

### `DELETE /workers/{id}/consent`
Withdraw consent immediately revoking all voiceprints.
```bash
curl -X DELETE http://localhost:8000/api/v1/workers/{worker_id}/consent \
  -H "Authorization: Bearer <TOKEN>"
```

---

## 3. Voice Enrollment (DetectifAI Eidos) (`/workers/{id}/voice-enrollment`)

### `POST /workers/{id}/voice-enrollment`
Enroll worker voiceprint using 16kHz PCM WAV audio (4–120 seconds).
```bash
curl -X POST http://localhost:8000/api/v1/workers/{worker_id}/voice-enrollment \
  -H "Authorization: Bearer <TOKEN>" \
  -F "file=@sample_voice_16khz.wav;type=audio/wav"
```

---

## 4. Shift & Checkpoint Management (`/shifts`)

### `POST /shifts`
Schedule a new shift.
```bash
curl -X POST http://localhost:8000/api/v1/shifts \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"worker_id": "<WORKER_ID>"}'
```

### `POST /shifts/{id}/start`
Activate a shift when the delivery partner begins work.
```bash
curl -X POST http://localhost:8000/api/v1/shifts/{shift_id}/start \
  -H "Authorization: Bearer <TOKEN>"
```

### `POST /shifts/{id}/checkpoints/trigger`
Trigger a stationary verification checkpoint (e.g. at restaurant pickup or dark store).
```bash
curl -X POST http://localhost:8000/api/v1/shifts/{shift_id}/checkpoints/trigger \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "trigger_type": "STATIONARY_PICKUP",
    "location_label": "Meghana Foods Koramangala",
    "stationary_confirmed": true
  }'
```

---

## 5. Verification Pipeline (`/verification`)

### `POST /verification/challenge`
Request a dynamic single-use 3-word challenge.
```bash
curl -X POST http://localhost:8000/api/v1/verification/challenge \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"worker_id": "<WORKER_ID>", "checkpoint_id": "<CHECKPOINT_ID>"}'
```
Response:
```json
{
  "success": true,
  "data": {
    "session_token": "sess_89a2bc1d...",
    "challenge_phrase": "blue elephant seven",
    "expires_at": "2026-11-25T12:05:00Z"
  }
}
```

### `POST /verification/submit`
Submit audio repeating the dynamic phrase for dual-engine evaluation.
```bash
curl -X POST http://localhost:8000/api/v1/verification/submit \
  -H "Authorization: Bearer <TOKEN>" \
  -F "session_token=sess_89a2bc1d..." \
  -F "file=@verification_phrase.wav;type=audio/wav"
```

---

## 6. Mock Platform Dispatch Webhooks (`/integrations`)

### `POST /integrations/platform/events`
Ingest simulated dispatch events from Swiggy, Zomato, Zepto, or Urban Company.
```bash
curl -X POST http://localhost:8000/api/v1/integrations/platform/events \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "platform_name": "Swiggy",
    "event_type": "ARRIVED_AT_STORE",
    "external_worker_id": "SWI_BLR_101",
    "event_payload": {
      "store_name": "Empire Restaurant Indiranagar",
      "geo_lat": 12.9716,
      "geo_lng": 77.5946
    }
  }'
```

---

## 7. Fraud Intelligence & Analytics (`/analytics`, `/alerts`, `/investigations`)

### `GET /analytics/overview`
Retrieve high-level fleet fraud, verification success rate, and active shift counts.
```bash
curl -X GET http://localhost:8000/api/v1/analytics/overview \
  -H "Authorization: Bearer <TOKEN>"
```

### `GET /alerts`
List open fraud alerts categorized by risk severity (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`).
```bash
curl -X GET http://localhost:8000/api/v1/alerts \
  -H "Authorization: Bearer <TOKEN>"
```
