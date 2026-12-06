from datetime import date, datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ReminderMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    appointment_id: UUID
    direction: str
    channel: str
    sender_or_recipient: str
    message_body: str
    parsed_intent: Optional[str] = None
    created_at: datetime


class AppointmentCreate(BaseModel):
    patient_id: Optional[UUID] = None
    patient_name: str = Field(min_length=2, max_length=200)
    patient_phone: str = Field(min_length=5, max_length=40)
    patient_email: Optional[str] = None
    department: str = "Internal Medicine"
    clinician_id: Optional[UUID] = None
    clinician_name: str = "Dr. Sarah Patel, MD"
    visit_type: str = "Outpatient Consultation"
    scheduled_start: datetime
    scheduled_end: datetime
    reminder_channel: str = Field(default="sms", pattern="^(sms|whatsapp)$")
    notes: Optional[str] = None


class AppointmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    patient_id: Optional[UUID] = None
    patient_name: str
    patient_phone: str
    patient_email: Optional[str] = None
    department: str
    clinician_id: Optional[UUID] = None
    clinician_name: str
    visit_type: str
    scheduled_start: datetime
    scheduled_end: datetime
    status: str
    reminder_channel: str
    reminder_sent_at: Optional[datetime] = None
    confirmation_code: str
    notes: Optional[str] = None
    messages: List[ReminderMessageOut] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class SendReminderRequest(BaseModel):
    channel: str = Field(default="sms", pattern="^(sms|whatsapp)$")
    custom_message: Optional[str] = None


class InboundReplyRequest(BaseModel):
    appointment_id: Optional[UUID] = None
    confirmation_code: Optional[str] = None
    patient_phone: Optional[str] = None
    channel: str = Field(default="sms", pattern="^(sms|whatsapp)$")
    message_body: str = Field(min_length=1)


class InboundReplyResult(BaseModel):
    appointment: AppointmentOut
    parsed_intent: str
    reply_message: str
    backfilled_appointment: Optional[AppointmentOut] = None
    matched_waitlist_id: Optional[UUID] = None


class WaitlistCreate(BaseModel):
    patient_id: Optional[UUID] = None
    patient_name: str = Field(min_length=2, max_length=200)
    patient_phone: str = Field(min_length=5, max_length=40)
    patient_email: Optional[str] = None
    department: str = "Internal Medicine"
    preferred_clinician: Optional[str] = None
    preferred_window: str = Field(default="any", pattern="^(morning|afternoon|any)$")
    urgency_score: int = Field(default=5, ge=1, le=10)


class WaitlistOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    patient_id: Optional[UUID] = None
    patient_name: str
    patient_phone: str
    patient_email: Optional[str] = None
    department: str
    preferred_clinician: Optional[str] = None
    preferred_window: str
    urgency_score: int
    status: str
    matched_appointment_id: Optional[UUID] = None
    created_at: datetime


class StaffMemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    staff_role: str
    department: str
    certifications: List[str]
    max_weekly_hours: int
    hourly_rate: float
    is_active: bool
    assigned_weekly_hours: float = 0.0


class VolumeForecastIn(BaseModel):
    department: str
    forecast_date: date
    shift_window: str = Field(pattern="^(morning|afternoon|night)$")
    predicted_patients: int = Field(ge=1, le=200)
    required_certifications: List[str] = Field(default_factory=list)


class VolumeForecastOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    department: str
    forecast_date: date
    shift_window: str
    predicted_patients: int
    required_physicians: int
    required_nurses: int
    required_certifications: List[str]


class RosterGenerateRequest(BaseModel):
    department: str = "Emergency & Urgent Care"
    start_date: date
    days: int = Field(default=3, ge=1, le=14)


class StaffShiftOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    staff_member_id: UUID
    staff_name: str = ""
    staff_role: str = ""
    staff_certifications: List[str] = Field(default_factory=list)
    department: str
    shift_date: date
    shift_window: str
    start_time: datetime
    end_time: datetime
    hours: float
    status: str
    generated_by_rule: bool
    notes: Optional[str] = None


class RosterGenerateResponse(BaseModel):
    department: str
    created_shifts: List[StaffShiftOut]
    unfilled_gaps: List[Dict[str, Any]]


class ShiftSwapCreate(BaseModel):
    shift_id: UUID
    target_staff_id: UUID
    reason: str = Field(min_length=3)


class ShiftSwapReview(BaseModel):
    decision: str = Field(pattern="^(approved|rejected)$")
    review_notes: Optional[str] = None


class ShiftSwapOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    shift_id: UUID
    requesting_staff_id: UUID
    requesting_staff_name: str = ""
    target_staff_id: Optional[UUID] = None
    target_staff_name: str = ""
    department: str = ""
    shift_date: Optional[date] = None
    shift_window: str = ""
    reason: str
    eligibility_check: Dict[str, Any]
    status: str
    reviewed_at: Optional[datetime] = None
    review_notes: Optional[str] = None
    created_at: datetime
