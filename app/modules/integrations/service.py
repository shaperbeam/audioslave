from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import (
    PlatformEvent, Worker, Shift, Checkpoint, Organization
)
from app.core.constants import ShiftStatus, CheckpointStatus, CheckpointTriggerType, AccountStatus, EnrollmentStatus
from app.core.exceptions import NotFoundError, ValidationError
from app.schemas.integrations import (
    PlatformEventRequest, PlatformEventResponse, PlatformConfigResponse
)

SUPPORTED_PLATFORMS = [
    {
        "platform_name": "Swiggy",
        "display_name": "Swiggy Delivery Fleet (Mock)",
        "supported_events": ["RIDER_ONBOARDED", "SHIFT_STARTED", "ARRIVED_AT_STORE", "ORDER_PICKED_UP", "SHIFT_ENDED"],
        "webhook_endpoint": "/api/v1/integrations/platform/events",
        "description": "Simulated dispatch events for food delivery riders in Bengaluru."
    },
    {
        "platform_name": "Zomato",
        "display_name": "Zomato Express (Mock)",
        "supported_events": ["RIDER_ONBOARDED", "SHIFT_STARTED", "ARRIVED_AT_STORE", "ORDER_PICKED_UP", "SHIFT_ENDED"],
        "webhook_endpoint": "/api/v1/integrations/platform/events",
        "description": "Simulated order assignment and delivery check-in webhooks."
    },
    {
        "platform_name": "Zepto",
        "display_name": "Zepto Quick Commerce (Mock)",
        "supported_events": ["RIDER_ONBOARDED", "SHIFT_STARTED", "ARRIVED_AT_STORE", "ORDER_PICKED_UP", "SHIFT_ENDED"],
        "webhook_endpoint": "/api/v1/integrations/platform/events",
        "description": "10-minute grocery delivery dispatch and dark-store arrival triggers."
    },
    {
        "platform_name": "Urban Company",
        "display_name": "Urban Company Home Services (Mock)",
        "supported_events": ["RIDER_ONBOARDED", "SHIFT_STARTED", "ARRIVED_AT_STORE", "SHIFT_ENDED"],
        "webhook_endpoint": "/api/v1/integrations/platform/events",
        "description": "Home service partner arrival and pre-job voice verification."
    }
]

class PlatformIntegrationService:
    @staticmethod
    async def process_event(
        db: AsyncSession,
        org_id: str,
        req: PlatformEventRequest
    ) -> PlatformEventResponse:
        now = datetime.now(timezone.utc)

        # 1. Store raw inbound platform event
        event_record = PlatformEvent(
            platform_name=req.platform_name,
            event_type=req.event_type,
            event_payload=req.event_payload
        )
        db.add(event_record)
        await db.flush()

        action_taken = "EVENT_ACKNOWLEDGED"
        details: Dict[str, Any] = {}

        # 2. Worker lookup or auto-sync
        w_stmt = select(Worker).where(
            Worker.organization_id == org_id,
            Worker.external_worker_id == req.external_worker_id
        )
        w_res = await db.execute(w_stmt)
        worker = w_res.scalar_one_or_none()

        if req.event_type == "RIDER_ONBOARDED":
            if not worker:
                name = req.event_payload.get("name", f"Partner {req.external_worker_id}")
                phone = req.event_payload.get("phone", "+919800000000")
                worker = Worker(
                    organization_id=org_id,
                    external_worker_id=req.external_worker_id,
                    name=name,
                    phone_number=phone,
                    gig_platform=req.platform_name,
                    account_status=AccountStatus.ACTIVE,
                    enrollment_status=EnrollmentStatus.NOT_ENROLLED
                )
                db.add(worker)
                await db.commit()
                action_taken = "WORKER_PROVISIONED"
                details = {"worker_id": worker.id, "name": worker.name}
            else:
                action_taken = "WORKER_ALREADY_EXISTS"
                details = {"worker_id": worker.id}

        elif req.event_type == "SHIFT_STARTED":
            if not worker:
                raise NotFoundError("Worker with external ID", req.external_worker_id)

            # Create or activate shift
            shift = Shift(
                organization_id=org_id,
                worker_id=worker.id,
                status=ShiftStatus.ACTIVE,
                scheduled_start=now,
                started_at=now,
                scheduled_end=now + timedelta(hours=8)
            )
            db.add(shift)
            await db.commit()
            action_taken = "SHIFT_ACTIVATED"
            details = {"shift_id": shift.id, "started_at": str(shift.started_at)}

        elif req.event_type == "ARRIVED_AT_STORE":
            if not worker:
                raise NotFoundError("Worker with external ID", req.external_worker_id)

            # Find active shift
            s_stmt = select(Shift).where(
                Shift.worker_id == worker.id,
                Shift.status == ShiftStatus.ACTIVE
            ).order_by(Shift.started_at.desc())
            s_res = await db.execute(s_stmt)
            active_shift = s_res.scalars().first()

            if not active_shift:
                # Auto-create active shift if missing in mock mode
                active_shift = Shift(
                    organization_id=org_id,
                    worker_id=worker.id,
                    status=ShiftStatus.ACTIVE,
                    scheduled_start=now,
                    started_at=now
                )
                db.add(active_shift)
                await db.flush()

            store_name = req.event_payload.get("store_name", "Restaurant Hub / Dark Store")
            checkpoint = Checkpoint(
                shift_id=active_shift.id,
                scheduled_time=now,
                deadline_time=now + timedelta(minutes=10),
                trigger_type=CheckpointTriggerType.STATIONARY_PICKUP,
                status=CheckpointStatus.PENDING,
                stationary_confirmed=True,
                location_label=store_name
            )
            db.add(checkpoint)
            await db.commit()
            await db.refresh(checkpoint)

            action_taken = "STATIONARY_CHECKPOINT_TRIGGERED"
            details = {
                "checkpoint_id": checkpoint.id,
                "shift_id": active_shift.id,
                "location": store_name,
                "verification_ready": True
            }

        elif req.event_type == "ORDER_PICKED_UP":
            if not worker:
                raise NotFoundError("Worker with external ID", req.external_worker_id)
            action_taken = "ORDER_PICKUP_RECORDED"
            details = {"order_id": req.event_payload.get("order_id", "UNKNOWN")}

        elif req.event_type == "SHIFT_ENDED":
            if worker:
                s_stmt = select(Shift).where(
                    Shift.worker_id == worker.id,
                    Shift.status == ShiftStatus.ACTIVE
                )
                s_res = await db.execute(s_stmt)
                for active_s in s_res.scalars().all():
                    active_s.status = ShiftStatus.COMPLETED
                    active_s.completed_at = now
                await db.commit()
            action_taken = "SHIFTS_CLOSED"

        return PlatformEventResponse(
            event_id=event_record.id,
            platform_name=req.platform_name,
            event_type=req.event_type,
            status="SUCCESS",
            action_taken=action_taken,
            details=details,
            received_at=event_record.received_at
        )

    @staticmethod
    def list_supported_platforms() -> List[PlatformConfigResponse]:
        return [
            PlatformConfigResponse(
                platform_name=p["platform_name"],
                display_name=p["display_name"],
                supported_events=p["supported_events"],
                webhook_endpoint=p["webhook_endpoint"],
                is_mock=True,
                description=p["description"]
            )
            for p in SUPPORTED_PLATFORMS
        ]
