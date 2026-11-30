from fastapi import APIRouter
from app.api.v1.auth import router as auth_router
from app.api.v1.organizations import router as orgs_router
from app.api.v1.workers import router as workers_router
from app.api.v1.enrollment import router as enrollment_router
from app.api.v1.verification import router as verification_router
from app.api.v1.shifts import router as shifts_router
from app.api.v1.risk import router as risk_router
from app.api.v1.alerts import router as alerts_router
from app.api.v1.investigations import router as investigations_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.integrations import router as integrations_router

api_v1_router = APIRouter(prefix="/api/v1")

# Core Foundation Routers
api_v1_router.include_router(auth_router)
api_v1_router.include_router(orgs_router)

# Phase 3: Worker Management & Voice Enrollment Routers
api_v1_router.include_router(workers_router)
api_v1_router.include_router(enrollment_router)

# Phase 4: Voice Verification & Dual-Engine Pipeline
api_v1_router.include_router(verification_router)

# Phase 5: Workforce Integrity & Shift Checkpoint Scheduler
api_v1_router.include_router(shifts_router)

# Phase 6: Fraud Intelligence, Risk, Alerts, Investigations & Analytics
api_v1_router.include_router(risk_router)
api_v1_router.include_router(alerts_router)
api_v1_router.include_router(investigations_router)
api_v1_router.include_router(analytics_router)

# Phase 7: Mock Gig Platform Webhook Integrations
api_v1_router.include_router(integrations_router)
