# GIGGUARD 2.0 — Reddit Submission Copy

**Suggested Subreddits:** `r/developersIndia`, `r/fintech`, `r/cybersecurity`  
**Suggested Post Title:**  
`We built an AI voice-biometric layer to kill account renting & proxy delivery fraud in India (Swiggy, Zomato, Zepto) — GIGGUARD 2.0 [Backend Architecture & Demo]`

---

### Reddit Post Body

Hey r/developersIndia!

If you order food on Swiggy/Zomato or groceries on Zepto/Blinkit, you’ve probably noticed: the delivery partner who arrives at your door is sometimes completely different from the photo and name on your app.

### The Problem: Account Renting Syndicates
In quick-commerce and delivery fleets across Bengaluru, Mumbai, and Delhi, **account renting** is an open secret:
1. A registered partner passes onboarding KYC, Aadhaar verification, and police checks.
2. The partner rents their active app login to an unauthorized individual for ₹400–₹600/day.
3. The proxy works the shifts without any background verification, creating severe customer safety, regulatory, and food handling liabilities.

Existing selfie checks don't solve this—riders spoof them with phone screens, or worse, try snapping selfies while riding on Bangalore traffic intersections.

---

### Our Solution: GIGGUARD 2.0
We built **GIGGUARD 2.0**, an AI-powered voice biometric and fraud prevention backend for Indian gig fleets.

Instead of interrupting drivers on the road, GIGGUARD triggers non-intrusive voice verification **exclusively at stationary checkpoints** (e.g. when the partner arrives at a restaurant or dark-store pickup counter).

#### Architecture & Dual-Engine Biometrics
We integrated with official upstream **DetectifAI** models:
1. **DetectifAI Eidos (Speaker Verification)**: Evaluates whether the voice belongs to the enrolled delivery partner (1:1 biometric speaker matching).
2. **DetectifAI Aletheia (Deepfake Detection)**: Analyzes acoustic features to detect synthetic speech, ElevenLabs voice cloning, and AI TTS attacks.
3. **Engine C (Workforce Integrity & Anti-Replay)**:
   - Dynamic 3-word single-use challenge phrase ("blue elephant seven") via Whisper-compatible STT.
   - SHA-256 and acoustic fingerprint deduplication to stop WhatsApp voice note replay attacks.
   - Deterministic risk engine ($0\text{--}100$) with calibrated actions (`ALLOW`, `STEP_UP_SELFIE`, `INVESTIGATE`, `FREEZE_SHIFT`).

---

### India DPDP Act 2023 Compliance
Voice biometrics are sensitive personal data. We designed GIGGUARD with privacy-by-design:
- **Zero Raw Audio Storage**: Audio files are processed entirely in-memory and discarded immediately after feature extraction.
- **Explicit Consent**: Consent tracking with instant revocation (`DELETE /api/v1/workers/{id}/consent` immediately revokes voiceprints).
- **Rule 03 ("Evidence, Not Proof")**: Acoustic clipping or high noise triggers a secondary selfie step-up rather than locking a hard-working delivery rider out of their shift.

---

### Tech Stack & Test Suite
- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2.0 (asyncpg / aiosqlite), Pydantic v2, Redis.
- **Audio Processing:** Librosa, SoundFile, 16kHz PCM WAV validation.
- **Testing:** 47 automated tests covering unit, multi-tenant isolation, security, and full E2E delivery shifts with 100% pass rate.
- **Pre-seeded Demo:** Standalone CLI tool demonstrating 10 real-world fraud scenarios (proxy riders, deepfakes, WhatsApp replays, multi-shift syndicates).

Check out the interactive OpenAPI docs at `/docs` or run the demo script:
```powershell
python scripts/seed/seed_data.py
python scripts/demo/run_demo_scenarios.py
```

Would love to hear your thoughts, feedback on the architecture, and how your teams handle biometric privacy under the new DPDP regulations!
