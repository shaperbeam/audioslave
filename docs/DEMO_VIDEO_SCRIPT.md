# GIGGUARD 2.0 — 2-Minute Hackathon Demo Video Script

**Target Time:** 120 Seconds (2:00)  
**Tone:** Technical, confident, architectural, practical.  
**Audience:** Judges, Cybersecurity Engineers, Platform Architects.

---

### [0:00 – 0:20] Hook: The Indian Quick-Commerce Fraud Epidemic
*(Visual: Show headline graphics: "Account Renting in Food Delivery & Dark Stores")*

> **Speaker:**  
> "In India’s $10 Billion quick-commerce and delivery economy—across Swiggy, Zomato, Zepto, and Urban Company—hundreds of thousands of riders are on the road daily.  
> But there is an open secret: **Account Renting**.  
> A rider clears police checks and Aadhaar KYC, then rents their delivery app account to an unverified third party for ₹500 a day.  
> Today’s periodic selfies are useless: riders spoof them with photos, or worse, get distracted while driving.  
> Meet **GIGGUARD 2.0**: The AI-powered voice biometric and anti-proxy verification layer."

---

### [0:20 – 0:50] The Architecture & Dual-Engine DetectifAI Integration
*(Visual: Show GIGGUARD Architectural Diagram & Swagger UI at `/docs`)*

> **Speaker:**  
> "GIGGUARD operates exclusively at stationary checkpoints—like when a partner arrives at a restaurant or dark-store hub.  
> We built a modular monolith around three logically independent engines:
> - **Engine A: Identity Verification**, powered by **DetectifAI Eidos** for 1:1 speaker verification.
> - **Engine B: Voice Authenticity**, powered by **DetectifAI Aletheia** for AI deepfake and synthetic voice detection.
> - **Engine C: Workforce Integrity**, our custom backend managing dynamic single-use challenges, anti-replay hash deduplication, and DPDP Act compliance."

---

### [0:50 – 1:30] Live Demonstration: Catching Fraud in Real-Time
*(Visual: Terminal running `python scripts/demo/run_demo_scenarios.py` showing ASCII tables)*

> **Speaker:**  
> "Let’s watch the system in action across our 10 real-world scenarios:
> - **Scenario 1:** Legitimate Swiggy rider Ramesh speaks the dynamic 3-word challenge. STT matches, Eidos confirms 94% biometric similarity, Aletheia confirms human speech. Risk score: 5. **Verdict: ALLOW.**
> - **Scenario 2:** An unauthorized proxy driver takes the shift. STT matches the challenge, but Eidos detects a biometric mismatch with only 18% similarity. GIGGUARD calculates 90 risk points. **Action: FREEZE SHIFT.**
> - **Scenario 3:** A fraud syndicate uses an ElevenLabs voice clone. Eidos matches the cloned voice, but **DetectifAI Aletheia** catches the synthetic frequency anomalies with a 97% synthetic score. **Action: FREEZE SHIFT.**
> - **Scenario 4:** An attacker replays a pre-recorded WhatsApp audio note. Our anti-replay engine matches the exact SHA-256 fingerprint from earlier today. Instantly intercepted."

---

### [1:30 – 1:50] India DPDP Act Compliance & Rule 03
*(Visual: Show code snippet of ephemeral audio buffer and consent withdrawal test)*

> **Speaker:**  
> "Crucially, GIGGUARD complies strictly with India's DPDP Act 2023.  
> - We require explicit biometric consent. If a worker withdraws consent, their voiceprint is immediately revoked.
> - We **never store raw audio files**—recordings are processed in-memory and discarded after feature extraction.
> - And we follow Rule 03: **A score is evidence, not proof.** Borderline noise triggers a step-up selfie, not an automatic ban."

---

### [1:50 – 2:00] Conclusion & Impact
*(Visual: Show 47/47 passing tests and GitHub repository)*

> **Speaker:**  
> "With 47 comprehensive automated tests, full OpenAPI documentation, and native multi-tenant isolation, GIGGUARD 2.0 transforms gig worker identity from a trust loophole into a secure, verifiable asset.  
> Thank you!"
