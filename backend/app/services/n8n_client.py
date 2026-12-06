from typing import Any, Dict
import uuid

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.intake import WorkflowEvent


def dispatch_n8n_event(
    db: Session,
    event_type: str,
    payload: Dict[str, Any],
    intake_session_id: uuid.UUID | None = None,
    patient_id: uuid.UUID | None = None,
    module: str = "patient_intake",
    target_url_override: str | None = None,
) -> WorkflowEvent:
    """Emit an automation event to n8n webhook and persist an audit record in workflow_events."""
    if target_url_override:
        target_url = target_url_override
    elif module == "appointment_scheduling":
        target_url = settings.N8N_SCHEDULING_WEBHOOK_URL
    elif module == "revenue_cycle":
        target_url = settings.N8N_BILLING_WEBHOOK_URL
    elif module == "clinical_triage":
        target_url = settings.N8N_CLINICAL_WEBHOOK_URL
    elif module == "facility_operations":
        target_url = settings.N8N_OPERATIONS_WEBHOOK_URL
    else:
        target_url = settings.N8N_WEBHOOK_URL
    envelope = {
        "module": module,
        "event_type": event_type,
        "intake_session_id": str(intake_session_id) if intake_session_id else None,
        "patient_id": str(patient_id) if patient_id else None,
        "data": payload,
    }

    delivery_status = "simulated_local"
    http_status: int | None = None
    response_body: str | None = None

    if target_url:
        try:
            with httpx.Client(timeout=3.0) as client:
                resp = client.post(
                    target_url,
                    json=envelope,
                    headers={"X-Hospital-Webhook-Secret": settings.N8N_WEBHOOK_SECRET},
                )
            http_status = resp.status_code
            response_body = resp.text[:1000]
            if 200 <= resp.status_code < 300:
                delivery_status = "dispatched"
            elif resp.status_code == 404:
                # n8n is reachable but workflow webhook is not yet activated in the n8n UI
                delivery_status = "simulated_local"
            else:
                delivery_status = "failed"
        except Exception as exc:
            delivery_status = "simulated_local"
            response_body = f"n8n webhook unreachable ({type(exc).__name__}); recorded locally"

    event = WorkflowEvent(
        module=module,
        event_type=event_type,
        intake_session_id=intake_session_id,
        patient_id=patient_id,
        payload=envelope,
        target_url=target_url,
        delivery_status=delivery_status,
        http_status=http_status,
        response_body=response_body,
    )
    db.add(event)
    db.flush()
    return event
