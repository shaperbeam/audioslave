# GIGGUARD 2.0 — Hackathon Demonstration Guide

## 1. Quick Demonstration Execution

GIGGUARD 2.0 includes automated demonstration tooling to validate all 10 core fraud scenarios within seconds.

### Step 1: Ensure Virtual Environment & Dependencies
```powershell
.\.venv\Scripts\activate
pip install -r requirements.txt
```

### Step 2: Seed the Database
Populates 4 enterprise organizations (Swiggy, Zomato, Zepto, Urban Company), 32 enrolled Indian gig workers, and 10 pre-staged fraud scenarios:
```powershell
python scripts/seed/seed_data.py
```

### Step 3: Run the Interactive Demo Scenarios
```powershell
python scripts/demo/run_demo_scenarios.py
```

---

## 2. Walkthrough of the 10 Pre-Staged Scenarios

| Scenario ID | Name & Target | Evidence & Detection Signal | Calibrated Action |
| :---: | :--- | :--- | :---: |
| **01** | **Legitimate Worker**<br>Ramesh Kumar (Swiggy) | STT Match (0.98), Eidos Match (0.94), Aletheia Human (0.02). Clean audio. | `[ ALLOW / PASS ]`<br>Risk Score: 5 |
| **02** | **Proxy Worker / Account Renting**<br>Sunil Gowda (Swiggy) | Eidos Similarity: 0.18 (`NO_MATCH`). Unauthorized friend driving shift. | `[ FREEZE SHIFT & ACCOUNT ]`<br>Risk Score: 90 |
| **03** | **AI Voice Clone / Deepfake**<br>Nagaraj S (Swiggy) | Aletheia Synthetic Score: 0.97 (`FAKE`). ElevenLabs voice clone intercepted. | `[ FREEZE SHIFT & ACCOUNT ]`<br>Risk Score: 95 |
| **04** | **Replayed Audio Attack**<br>Suresh Babu (Swiggy) | Duplicate SHA-256 audio hash detected from previous session. | `[ FREEZE SHIFT & ACCOUNT ]`<br>Risk Score: 90 |
| **05** | **Challenge Mismatch**<br>Ganesh Hegde (Swiggy) | STT Word Error Rate: 0.88. Spoken words did not match dynamic 3-word challenge. | `[ STEP-UP VERIFICATION ]`<br>Risk Score: 45 |
| **06** | **Repeated Failed Verifications**<br>Manjunath Reddy (Swiggy) | 3 consecutive checkpoint failures in a single active delivery shift. | `[ ESCALATE TO FRAUD DESK ]`<br>Risk Score: 75 |
| **07** | **Missed Checkpoints**<br>Kiran Maiya (Swiggy) | Driver repeatedly ignored stationary pickup prompts at dark store. | `[ STEP-UP VERIFICATION ]`<br>Risk Score: 40 |
| **08** | **Provider Degraded Fallback**<br>Rajesh Shetty (Swiggy) | Upstream provider timeout safely routed through fallback without locking worker out. | `[ ESCALATE TO FRAUD DESK ]`<br>Risk Score: 50 |
| **09** | **Distorted Audio / Clipping**<br>Venkatesh Prasad (Swiggy) | Heavy microphone saturation, acoustic clipping, and road traffic noise. | `[ STEP-UP VERIFICATION ]`<br>Risk Score: 40 |
| **10** | **Multi-Shift Fraud Syndicate**<br>Basavaraj Bommai (Swiggy) | Syndicate speaker cluster active across multiple delivery driver accounts. | `[ FREEZE SHIFT & ACCOUNT ]`<br>Risk Score: 95 |

---

## 3. Interactive Swagger UI Exploration

Start the server:
```powershell
uvicorn app.main:app --reload --port 8000
```
Open **[http://localhost:8000/docs](http://localhost:8000/docs)** to test via the OpenAPI UI.

### Test Credentials (Pre-seeded):
- **Swiggy Fleet Admin**:
  - Email: `admin@swiggy.com`
  - Password: `Swiggy123!`
- **Global Super Admin**:
  - Email: `admin@gigguard.internal`
  - Password: `AdminPassword123!`
