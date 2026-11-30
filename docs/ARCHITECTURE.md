# GIGGUARD 2.0 — Architecture Specification

## 1. Executive Summary

**GIGGUARD** is a multi-tenant, voice-based workforce identity verification and fraud prevention platform built specifically to combat **account renting**, **proxy-worker fraud**, and **unauthorized fleet access** across India's rapid-delivery, quick-commerce, and on-demand logistics sectors (e.g., Swiggy, Zomato, Zepto, Urban Company).

Traditional periodic selfie checks fail to ensure continuous identity during a shift and are vulnerable to print and screen replays. GIGGUARD introduces a non-intrusive, stationary voice-biometric checkpoint layer backed by **DetectifAI's dual biometric models**:
- **Eidos**: Speaker verification biometrics (enrolling and matching 1:1 voiceprints).
- **Aletheia**: Deepfake and synthetic voice detection (identifying AI TTS and voice cloning).

---

## 2. Core Architectural Principles

1. **Modular Monolith**: Designed for high cohesion and low coupling within FastAPI, allowing submodules (audio processing, risk scoring, integrations) to be split into standalone microservices if needed without requiring architectural rewrites.
2. **Three Independent Engines**:
   - **Engine A: Identity Verification Engine** (DetectifAI Eidos) — Verifies *who* is speaking.
   - **Engine B: Voice Authenticity Engine** (DetectifAI Aletheia) — Verifies *what* is speaking (genuine human vs synthetic AI).
   - **Engine C: Workforce Integrity Engine** (Custom Backend Services) — Verifies *context, shift validity, liveness, and liveness challenge matching*.
3. **Evidence, Not Proof (Rule 03)**: A biometric score is treated as probabilistic evidence, never absolute proof. High risk scores trigger calibrated operational workflows (`STEP_UP_SELFIE`, `INVESTIGATE`, `FREEZE_SHIFT`) rather than instant, unappealable worker bans.
4. **Data Minimization & DPDP Act Compliance**: Explicit biometric consent is mandatory. Raw voice audio is processed in memory and discarded immediately after feature extraction and verification; only cryptographic hashes and numerical similarity scores are retained.

---

## 3. High-Level System Architecture

```mermaid
flowchart TD
    subgraph ClientLayer ["Gig Platform / Mobile Client"]
        Client["Rider Mobile App / Dispatch Webhook"]
    end

    subgraph APIGateway ["GIGGUARD API Gateway (FastAPI)"]
        Auth["JWT & Multi-Tenant RBAC"]
        Router["API Router (/api/v1)"]
    end

    subgraph EngineC ["Engine C: Workforce Integrity"]
        Scheduler["Shift & Checkpoint Scheduler"]
        ChallengeGen["Dynamic Challenge Generator"]
        Validator["Audio Validator (16kHz PCM WAV)"]
        STT["Speech-to-Text & Text Normalizer"]
        AntiReplay["Anti-Replay & Liveness Service"]
        RiskEngine["Deterministic Risk Engine (0-100)"]
    end

    subgraph EngineA ["Engine A: Identity Verification"]
        EidosAdapter["DetectifAI Eidos Client"]
        EidosAPI["POST /v1/speakers/verify"]
    end

    subgraph EngineB ["Engine B: Voice Authenticity"]
        AletheiaAdapter["DetectifAI Aletheia Client"]
        AletheiaAPI["POST /v1/deepfake/detect"]
    end

    subgraph StorageLayer ["Data Persistence"]
        DB[(PostgreSQL / SQLite)]
        Cache[(Redis Cache & Session Broker)]
    end

    Client -->|HTTPS / REST| Auth
    Auth --> Router
    Router --> Scheduler
    Router --> Validator
    Validator --> ChallengeGen
    Validator --> STT
    Validator --> AntiReplay
    STT --> RiskEngine
    AntiReplay --> RiskEngine
    Router --> EidosAdapter
    Router --> AletheiaAdapter
    EidosAdapter --> EidosAPI
    AletheiaAdapter --> AletheiaAPI
    EidosAdapter --> RiskEngine
    AletheiaAdapter --> RiskEngine
    RiskEngine --> DB
    Scheduler --> DB
    Auth --> Cache
```

---

## 4. Complete Verification Pipeline Sequence

```mermaid
sequenceDiagram
    autonumber
    actor Rider as Gig Worker (Stationary)
    participant Dispatch as Platform Dispatch Webhook
    participant GG as GIGGUARD API
    participant STT as Whisper / STT Adapter
    participant Liveness as Anti-Replay Engine
    participant Eidos as DetectifAI Eidos
    participant Aletheia as DetectifAI Aletheia
    participant Risk as Risk Scoring Engine
    participant Admin as Fraud Ops Desk

    Dispatch->>GG: POST /integrations/platform/events (ARRIVED_AT_STORE)
    GG->>GG: Create Stationary Checkpoint (PENDING)
    Rider->>GG: POST /verification/challenge (worker_id, checkpoint_id)
    GG-->>Rider: Return dynamic 3-word phrase ("blue elephant seven") & session_token
    Rider->>GG: POST /verification/submit (WAV audio + session_token)
    
    rect rgb(240, 248, 255)
        Note over GG,STT: Step 1: Format Validation & Challenge Matching
        GG->>GG: Validate WAV (16kHz, mono, 4-120s, SHA-256)
        GG->>STT: Transcribe audio
        STT-->>GG: "blue elephant 7" (Match: TRUE, Confidence: 0.98)
    end

    rect rgb(255, 250, 240)
        Note over GG,Liveness: Step 2: Anti-Replay & Liveness
        GG->>Liveness: Check SHA-256 deduplication & signal SNR
        Liveness-->>GG: Duplicate: FALSE, Clipping: NORMAL
    end

    rect rgb(240, 255, 240)
        Note over GG,Aletheia: Step 3: Dual-Engine Biometrics (Concurrent)
        par Eidos Speaker Verification
            GG->>Eidos: POST /v1/speakers/verify (audio, speaker_id)
            Eidos-->>GG: MATCH (Similarity: 0.94)
        and Aletheia Deepfake Detection
            GG->>Aletheia: POST /v1/deepfake/detect (audio)
            Aletheia-->>GG: REAL (Synthetic Score: 0.02)
        end
    end

    rect rgb(255, 240, 245)
        Note over GG,Risk: Step 4: Risk Evaluation & Action
        GG->>Risk: Evaluate multi-signal evidence matrix
        Risk-->>GG: Risk Score: 5/100, Action: ALLOW
        GG->>GG: Mark Checkpoint COMPLETED
    end

    GG-->>Rider: 200 OK (Verification Passed, Proceed with Order Pickup)
```

---

## 5. Risk Scoring & Decision Matrix

| Dimension | Metric | Safe / Pass | Suspicious | Critical Failure |
| :--- | :--- | :--- | :--- | :--- |
| **Challenge** | Word Error Rate (WER) | $< 0.20$ | $0.20 - 0.40$ | $> 0.40$ |
| **Anti-Replay** | SHA-256 Duplicate Check | Unique | — | Exact Duplicate Found |
| **Eidos Biometrics** | Speaker Similarity Score | $\ge 0.65$ | $0.50 - 0.64$ | $< 0.50$ |
| **Aletheia Deepfake** | Synthetic Probability Score | $< 0.30$ | $0.30 - 0.60$ | $\ge 0.60$ |
| **Checkpoint Context**| Stationary Confirmation | Confirmed Stationary | In Motion | Repeated Missed |

### Calibrated Actions:
- **`ALLOW`** (Score 0–29): Verification passed. Checkpoint marked completed.
- **`STEP_UP_SELFIE`** (Score 30–59): Ambiguous or distorted audio. Worker prompted for quick secondary selfie/challenge before shift continuation.
- **`INVESTIGATE`** (Score 60–79): Case escalated to Fraud Desk queue. Shift remains active under close monitoring.
- **`FREEZE_SHIFT`** (Score 80–100): Clear proxy match or synthetic deepfake detected. Immediate shift suspension and account freeze pending human review.
