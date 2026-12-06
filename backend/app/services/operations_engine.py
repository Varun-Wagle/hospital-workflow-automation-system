from datetime import datetime, timezone
import secrets
from typing import Dict, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.operations import (
    HospitalBed,
    HousekeepingTask,
    InventoryItem,
    PurchaseOrder,
    UtilityComplianceLog,
)
from app.services.n8n_client import dispatch_n8n_event


DEFAULT_SAFE_BOUNDS: Dict[str, Tuple[float, float]] = {
    "vaccine_cold_chain": (2.0, 8.0),
    "medical_gas": (50.0, 55.0),
    "wastewater_effluent": (6.5, 8.5),
}


def process_inventory_scan(
    db: Session,
    item: InventoryItem,
    quantity_change: int,
) -> Tuple[InventoryItem, PurchaseOrder | None]:
    """Adjust inventory via barcode/RFID scan and auto-create a Purchase Order at or below par level."""
    now = datetime.now(timezone.utc)
    item.quantity_on_hand = max(0, item.quantity_on_hand + quantity_change)
    item.last_scanned_at = now
    db.add(item)
    db.flush()

    triggered_po: PurchaseOrder | None = None
    if item.quantity_on_hand <= item.par_level:
        existing_open = db.scalar(
            select(PurchaseOrder).where(
                PurchaseOrder.inventory_item_id == item.id,
                PurchaseOrder.status == "ordered",
            )
        )
        if not existing_open:
            order_qty = max(1, item.target_max_level - item.quantity_on_hand)
            triggered_po = PurchaseOrder(
                po_number=f"PO-{now.year}-{secrets.token_hex(2).upper()}",
                inventory_item_id=item.id,
                sku=item.sku,
                item_name=item.name,
                vendor_name=item.preferred_vendor,
                order_quantity=order_qty,
                estimated_cost=round(order_qty * item.unit_cost, 2),
                trigger_source="auto_par_level",
                status="ordered",
            )
            db.add(triggered_po)
            db.flush()

            dispatch_n8n_event(
                db=db,
                module="facility_operations",
                event_type="operations.po_auto_triggered",
                payload={
                    "po_number": triggered_po.po_number,
                    "sku": item.sku,
                    "item_name": item.name,
                    "quantity_on_hand": item.quantity_on_hand,
                    "par_level": item.par_level,
                    "order_quantity": order_qty,
                    "vendor_name": item.preferred_vendor,
                    "estimated_cost": triggered_po.estimated_cost,
                },
            )
    return item, triggered_po


def receive_purchase_order(db: Session, po: PurchaseOrder) -> PurchaseOrder:
    """Mark a purchase order received and replenish inventory stock."""
    now = datetime.now(timezone.utc)
    item = db.get(InventoryItem, po.inventory_item_id)
    if item:
        item.quantity_on_hand += po.order_quantity
        db.add(item)

    po.status = "received"
    po.received_at = now
    db.add(po)
    db.flush()

    dispatch_n8n_event(
        db=db,
        module="facility_operations",
        event_type="operations.po_received",
        payload={
            "po_number": po.po_number,
            "sku": po.sku,
            "order_quantity": po.order_quantity,
            "new_quantity_on_hand": item.quantity_on_hand if item else None,
        },
    )
    return po


def discharge_bed_and_trigger_evs(
    db: Session,
    bed: HospitalBed,
    triggered_by_name: str,
    priority: str = "standard",
    notes: str | None = None,
) -> Tuple[HospitalBed, HousekeepingTask]:
    """Discharge patient from bed, update bed dashboard to cleaning_pending, and alert EVS."""
    now = datetime.now(timezone.utc)
    discharged_patient = bed.current_patient_name

    bed.status = "cleaning_pending"
    bed.current_patient_name = None
    bed.current_patient_mrn = None
    bed.last_discharged_at = now
    db.add(bed)
    db.flush()

    task = HousekeepingTask(
        task_number=f"EVS-{now.year}-{secrets.token_hex(2).upper()}",
        bed_id=bed.id,
        bed_code=bed.bed_code,
        ward=bed.ward,
        discharged_patient_name=discharged_patient,
        triggered_by_name=triggered_by_name,
        priority=priority,
        status="pending",
        notes=notes or f"Sanitize & turn over room {bed.bed_code} after patient discharge.",
    )
    db.add(task)
    db.flush()

    dispatch_n8n_event(
        db=db,
        module="facility_operations",
        event_type="operations.discharge_housekeeping_triggered",
        payload={
            "bed_code": bed.bed_code,
            "ward": bed.ward,
            "task_number": task.task_number,
            "priority": priority,
            "discharged_patient": discharged_patient,
            "triggered_by": triggered_by_name,
        },
    )
    return bed, task


def complete_housekeeping_task(db: Session, task: HousekeepingTask) -> Tuple[HousekeepingTask, HospitalBed]:
    """Complete EVS room sanitization and mark the bed available in real time."""
    now = datetime.now(timezone.utc)
    task.status = "completed"
    task.completed_at = now
    db.add(task)

    bed = db.get(HospitalBed, task.bed_id)
    if bed:
        bed.status = "available"
        db.add(bed)
    db.flush()

    dispatch_n8n_event(
        db=db,
        module="facility_operations",
        event_type="operations.bed_ready",
        payload={
            "task_number": task.task_number,
            "bed_code": task.bed_code,
            "ward": task.ward,
            "bed_status": "available",
        },
    )
    return task, bed  # type: ignore[return-value]


def log_utility_compliance(
    db: Session,
    *,
    category: str,
    sensor_id: str,
    location: str,
    parameter_name: str,
    measured_value: float,
    unit: str,
    safe_min: float | None = None,
    safe_max: float | None = None,
    recorded_by_mode: str = "automated_sensor",
) -> UtilityComplianceLog:
    """Log cold-chain, medical gas, or wastewater telemetry and flag regulatory excursions."""
    now = datetime.now(timezone.utc)
    default_min, default_max = DEFAULT_SAFE_BOUNDS.get(category, (0.0, 100.0))
    resolved_min = safe_min if safe_min is not None else default_min
    resolved_max = safe_max if safe_max is not None else default_max

    in_range = resolved_min <= measured_value <= resolved_max
    status = "compliant" if in_range else "excursion"
    corrective = (
        None
        if in_range
        else f"EXCURSION ALERT: {parameter_name} measured {measured_value} {unit} (safe {resolved_min}-{resolved_max} {unit}). Facilities engineer notified."
    )

    log = UtilityComplianceLog(
        log_number=f"CMP-{now.year}-{secrets.token_hex(2).upper()}",
        category=category,
        sensor_id=sensor_id,
        location=location,
        parameter_name=parameter_name,
        measured_value=measured_value,
        unit=unit,
        safe_min=resolved_min,
        safe_max=resolved_max,
        status=status,
        recorded_by_mode=recorded_by_mode,
        corrective_action=corrective,
    )
    db.add(log)
    db.flush()

    dispatch_n8n_event(
        db=db,
        module="facility_operations",
        event_type="operations.compliance_excursion" if not in_range else "operations.compliance_logged",
        payload={
            "log_number": log.log_number,
            "category": category,
            "sensor_id": sensor_id,
            "parameter_name": parameter_name,
            "measured_value": measured_value,
            "unit": unit,
            "status": status,
        },
    )
    return log
