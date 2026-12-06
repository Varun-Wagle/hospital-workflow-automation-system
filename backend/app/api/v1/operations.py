from datetime import datetime, timezone
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, get_current_auth, require_permission
from app.core.config import settings
from app.core.database import get_db
from app.models.intake import WorkflowEvent
from app.models.operations import (
    HospitalBed,
    HousekeepingTask,
    InventoryItem,
    PurchaseOrder,
    UtilityComplianceLog,
)
from app.schemas.intake import WorkflowEventOut
from app.schemas.operations import (
    BedAdmitRequest,
    BedDischargeRequest,
    BedDischargeResponse,
    HospitalBedOut,
    HousekeepingTaskOut,
    InventoryItemOut,
    InventoryScanRequest,
    InventoryScanResponse,
    PurchaseOrderOut,
    UtilityComplianceOut,
    UtilityTelemetryCreate,
)
from app.services.operations_engine import (
    complete_housekeeping_task,
    discharge_bed_and_trigger_evs,
    log_utility_compliance,
    process_inventory_scan,
    receive_purchase_order,
)


router = APIRouter(
    prefix="/operations",
    tags=["Module 5: Supply Chain, Pharmacy & Facility Operations"],
)


@router.get("/inventory", response_model=List[InventoryItemOut])
def list_inventory_items(
    db: Session = Depends(get_db),
    _: AuthContext = Depends(get_current_auth),
):
    return list(db.scalars(select(InventoryItem).order_by(InventoryItem.name.asc())).all())


@router.post("/inventory/scan", response_model=InventoryScanResponse)
def scan_inventory_barcode_or_rfid(
    payload: InventoryScanRequest,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(require_permission("can_manage_inventory")),
):
    code = payload.barcode_or_sku.strip().upper()
    item = db.scalar(
        select(InventoryItem).where(
            or_(InventoryItem.barcode_rfid == code, InventoryItem.sku == code)
        )
    )
    if not item:
        raise HTTPException(status_code=404, detail=f"Inventory SKU/RFID '{code}' not found")

    updated_item, triggered_po = process_inventory_scan(db, item, payload.quantity_change)
    db.commit()
    db.refresh(updated_item)
    if triggered_po:
        db.refresh(triggered_po)

    return InventoryScanResponse(
        item=InventoryItemOut.model_validate(updated_item),
        below_par=updated_item.quantity_on_hand <= updated_item.par_level,
        purchase_order_triggered=(
            PurchaseOrderOut.model_validate(triggered_po) if triggered_po else None
        ),
    )


@router.get("/purchase-orders", response_model=List[PurchaseOrderOut])
def list_purchase_orders(
    db: Session = Depends(get_db),
    _: AuthContext = Depends(get_current_auth),
):
    return list(db.scalars(select(PurchaseOrder).order_by(PurchaseOrder.created_at.desc())).all())


@router.post("/purchase-orders/{po_id}/receive", response_model=PurchaseOrderOut)
def mark_po_received(
    po_id: UUID,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(require_permission("can_manage_inventory")),
):
    po = db.get(PurchaseOrder, po_id)
    if not po:
        raise HTTPException(status_code=404, detail="Purchase Order not found")
    if po.status == "received":
        raise HTTPException(status_code=400, detail="Purchase Order already received")

    receive_purchase_order(db, po)
    db.commit()
    db.refresh(po)
    return po


@router.get("/beds", response_model=List[HospitalBedOut])
def list_hospital_beds(
    ward: str | None = None,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(get_current_auth),
):
    stmt = select(HospitalBed).order_by(HospitalBed.bed_code.asc())
    if ward:
        stmt = stmt.where(HospitalBed.ward == ward)
    return list(db.scalars(stmt).all())


@router.post("/beds/{bed_id}/admit", response_model=HospitalBedOut)
def admit_patient_to_bed(
    bed_id: UUID,
    payload: BedAdmitRequest,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(require_permission("can_manage_bed_discharge")),
):
    bed = db.get(HospitalBed, bed_id)
    if not bed:
        raise HTTPException(status_code=404, detail="Hospital bed not found")
    if bed.status != "available":
        raise HTTPException(status_code=400, detail=f"Bed {bed.bed_code} is currently '{bed.status}'")

    bed.status = "occupied"
    bed.current_patient_name = payload.patient_name
    bed.current_patient_mrn = payload.patient_mrn
    bed.admitted_at = datetime.now(timezone.utc)
    db.add(bed)
    db.commit()
    db.refresh(bed)
    return bed


@router.post("/beds/{bed_id}/discharge", response_model=BedDischargeResponse)
def discharge_bed(
    bed_id: UUID,
    payload: BedDischargeRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_permission("can_manage_bed_discharge")),
):
    bed = db.get(HospitalBed, bed_id)
    if not bed:
        raise HTTPException(status_code=404, detail="Hospital bed not found")
    if bed.status != "occupied":
        raise HTTPException(status_code=400, detail=f"Bed {bed.bed_code} is not occupied")

    updated_bed, task = discharge_bed_and_trigger_evs(
        db,
        bed=bed,
        triggered_by_name=auth.user.full_name,
        priority=payload.priority,
        notes=payload.notes,
    )
    db.commit()
    db.refresh(updated_bed)
    db.refresh(task)
    return BedDischargeResponse(
        bed=HospitalBedOut.model_validate(updated_bed),
        housekeeping_task=HousekeepingTaskOut.model_validate(task),
    )


@router.get("/housekeeping", response_model=List[HousekeepingTaskOut])
def list_housekeeping_tasks(
    db: Session = Depends(get_db),
    _: AuthContext = Depends(get_current_auth),
):
    return list(db.scalars(select(HousekeepingTask).order_by(HousekeepingTask.triggered_at.desc())).all())


@router.post("/housekeeping/{task_id}/complete", response_model=BedDischargeResponse)
def mark_housekeeping_complete(
    task_id: UUID,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(get_current_auth),
):
    task = db.get(HousekeepingTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Housekeeping task not found")
    if task.status == "completed":
        raise HTTPException(status_code=400, detail="Housekeeping task already completed")

    completed_task, bed = complete_housekeeping_task(db, task)
    db.commit()
    db.refresh(completed_task)
    db.refresh(bed)
    return BedDischargeResponse(
        bed=HospitalBedOut.model_validate(bed),
        housekeeping_task=HousekeepingTaskOut.model_validate(completed_task),
    )


@router.get("/compliance", response_model=List[UtilityComplianceOut])
def list_compliance_logs(
    category: str | None = None,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(get_current_auth),
):
    stmt = select(UtilityComplianceLog).order_by(UtilityComplianceLog.recorded_at.desc())
    if category:
        stmt = stmt.where(UtilityComplianceLog.category == category)
    return list(db.scalars(stmt).all())


@router.post("/compliance/telemetry", response_model=UtilityComplianceOut, status_code=status.HTTP_201_CREATED)
def record_utility_telemetry(
    payload: UtilityTelemetryCreate,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(require_permission("can_manage_facility_compliance")),
):
    log = log_utility_compliance(
        db,
        category=payload.category,
        sensor_id=payload.sensor_id,
        location=payload.location,
        parameter_name=payload.parameter_name,
        measured_value=payload.measured_value,
        unit=payload.unit,
        safe_min=payload.safe_min,
        safe_max=payload.safe_max,
        recorded_by_mode=payload.recorded_by_mode,
    )
    db.commit()
    db.refresh(log)
    return log


@router.get("/workflow-events", response_model=List[WorkflowEventOut])
def list_operations_events(
    limit: int = 30,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_current_auth),
):
    if not (
        auth.policy.can_view_audit_logs
        or auth.policy.can_manage_inventory
        or auth.policy.can_manage_bed_discharge
        or auth.policy.can_manage_facility_compliance
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Role lacks permission to view facility operations workflow events",
        )
    stmt = (
        select(WorkflowEvent)
        .where(WorkflowEvent.module == "facility_operations")
        .order_by(WorkflowEvent.created_at.desc())
        .limit(min(limit, 200))
    )
    return list(db.scalars(stmt).all())


@router.post("/n8n/callback", status_code=status.HTTP_202_ACCEPTED)
def receive_operations_n8n_callback(
    payload: dict,
    x_hospital_webhook_secret: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    if x_hospital_webhook_secret != settings.N8N_WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Invalid webhook secret")

    event = WorkflowEvent(
        module="facility_operations",
        event_type=f"n8n.callback.{payload.get('event_type', 'ack')}",
        payload=payload,
        target_url="/api/v1/operations/n8n/callback",
        delivery_status="callback_received",
        http_status=202,
        response_body=str(payload.get("message", "Operations n8n callback recorded")),
    )
    db.add(event)
    db.commit()
    return {"status": "accepted", "event_id": str(event.id)}
