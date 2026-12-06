from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class InventoryScanRequest(BaseModel):
    barcode_or_sku: str = Field(min_length=2)
    quantity_change: int = Field(default=-5)


class InventoryItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sku: str
    barcode_rfid: str
    name: str
    category: str
    location: str
    unit: str
    quantity_on_hand: int
    par_level: int
    target_max_level: int
    unit_cost: float
    preferred_vendor: str
    last_scanned_at: Optional[datetime] = None
    updated_at: datetime


class PurchaseOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    po_number: str
    inventory_item_id: UUID
    sku: str
    item_name: str
    vendor_name: str
    order_quantity: int
    estimated_cost: float
    trigger_source: str
    status: str
    created_at: datetime
    received_at: Optional[datetime] = None


class InventoryScanResponse(BaseModel):
    item: InventoryItemOut
    below_par: bool
    purchase_order_triggered: Optional[PurchaseOrderOut] = None


class BedAdmitRequest(BaseModel):
    patient_name: str = Field(min_length=2)
    patient_mrn: Optional[str] = None


class BedDischargeRequest(BaseModel):
    priority: str = Field(default="standard", pattern="^(standard|stat_isolation)$")
    notes: Optional[str] = None


class HospitalBedOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    bed_code: str
    ward: str
    bed_type: str
    status: str
    current_patient_name: Optional[str] = None
    current_patient_mrn: Optional[str] = None
    admitted_at: Optional[datetime] = None
    last_discharged_at: Optional[datetime] = None
    updated_at: datetime


class HousekeepingTaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    task_number: str
    bed_id: UUID
    bed_code: str
    ward: str
    discharged_patient_name: Optional[str] = None
    triggered_by_name: str
    assigned_team: str
    priority: str
    status: str
    notes: Optional[str] = None
    triggered_at: datetime
    completed_at: Optional[datetime] = None


class BedDischargeResponse(BaseModel):
    bed: HospitalBedOut
    housekeeping_task: HousekeepingTaskOut


class UtilityTelemetryCreate(BaseModel):
    category: str = Field(pattern="^(vaccine_cold_chain|medical_gas|wastewater_effluent)$")
    sensor_id: str = Field(min_length=2)
    location: str = Field(min_length=2)
    parameter_name: str = Field(min_length=2)
    measured_value: float
    unit: str
    safe_min: Optional[float] = None
    safe_max: Optional[float] = None
    recorded_by_mode: str = Field(default="automated_sensor", pattern="^(automated_sensor|manual_audit)$")


class UtilityComplianceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    log_number: str
    category: str
    sensor_id: str
    location: str
    parameter_name: str
    measured_value: float
    unit: str
    safe_min: float
    safe_max: float
    status: str
    recorded_by_mode: str
    corrective_action: Optional[str] = None
    recorded_at: datetime
