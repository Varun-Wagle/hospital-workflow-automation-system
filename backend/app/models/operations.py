from datetime import datetime
import uuid

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.auth import utcnow


class InventoryItem(Base):
    __tablename__ = "inventory_items"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sku: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    barcode_rfid: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(60), default="consumables", nullable=False)
    location: Mapped[str] = mapped_column(String(120), default="Central Supply Room", nullable=False)
    unit: Mapped[str] = mapped_column(String(40), default="box", nullable=False)
    quantity_on_hand: Mapped[int] = mapped_column(Integer, nullable=False)
    par_level: Mapped[int] = mapped_column(Integer, nullable=False)
    target_max_level: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_cost: Mapped[float] = mapped_column(Float, default=12.5, nullable=False)
    preferred_vendor: Mapped[str] = mapped_column(String(160), default="MedLine Direct", nullable=False)
    last_scanned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    po_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    inventory_item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sku: Mapped[str] = mapped_column(String(40), nullable=False)
    item_name: Mapped[str] = mapped_column(String(200), nullable=False)
    vendor_name: Mapped[str] = mapped_column(String(160), nullable=False)
    order_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_cost: Mapped[float] = mapped_column(Float, nullable=False)
    trigger_source: Mapped[str] = mapped_column(String(40), default="auto_par_level", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="ordered", nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class HospitalBed(Base):
    __tablename__ = "hospital_beds"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    bed_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    ward: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    bed_type: Mapped[str] = mapped_column(String(40), default="Med-Surg", nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="available", nullable=False, index=True)
    current_patient_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    current_patient_mrn: Mapped[str | None] = mapped_column(String(40), nullable=True)
    admitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_discharged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class HousekeepingTask(Base):
    __tablename__ = "housekeeping_tasks"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    bed_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hospital_beds.id", ondelete="CASCADE"), nullable=False, index=True
    )
    bed_code: Mapped[str] = mapped_column(String(30), nullable=False)
    ward: Mapped[str] = mapped_column(String(100), nullable=False)
    discharged_patient_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    triggered_by_name: Mapped[str] = mapped_column(String(200), nullable=False)
    assigned_team: Mapped[str] = mapped_column(String(120), default="Environmental Services (EVS)", nullable=False)
    priority: Mapped[str] = mapped_column(String(30), default="standard", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    triggered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class UtilityComplianceLog(Base):
    __tablename__ = "utility_compliance_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    log_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(
        String(60), nullable=False, index=True
    )  # vaccine_cold_chain | medical_gas | wastewater_effluent
    sensor_id: Mapped[str] = mapped_column(String(80), nullable=False)
    location: Mapped[str] = mapped_column(String(160), nullable=False)
    parameter_name: Mapped[str] = mapped_column(String(120), nullable=False)
    measured_value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(40), nullable=False)
    safe_min: Mapped[float] = mapped_column(Float, nullable=False)
    safe_max: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, index=True)  # compliant | excursion
    recorded_by_mode: Mapped[str] = mapped_column(String(40), default="automated_sensor", nullable=False)
    corrective_action: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
