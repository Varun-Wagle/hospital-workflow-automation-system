from datetime import date, datetime, time, timedelta, timezone
import math
import re
import secrets
from typing import Any, Dict, List, Tuple
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.scheduling import (
    Appointment,
    ReminderMessageLog,
    ShiftSwapRequest,
    StaffMember,
    StaffShift,
    VolumeForecast,
    WaitlistEntry,
)
from app.services.n8n_client import dispatch_n8n_event


WINDOW_HOURS: Dict[str, Tuple[int, int]] = {
    "morning": (7, 15),
    "afternoon": (15, 23),
    "night": (23, 7),
}


def generate_confirmation_code() -> str:
    return f"APT-{secrets.token_hex(3).upper()}"


def parse_patient_reply_intent(message_body: str) -> Tuple[str, str | None]:
    """Classify two-way SMS/WhatsApp reply into confirm, cancel, reschedule, or unknown."""
    text = message_body.strip()
    upper = text.upper()

    if re.search(r"\b(CONFIRM|CONFIRMED|YES|Y|1|OK|COMING)\b", upper):
        return "confirm", None
    if re.search(r"\b(CANCEL|CANCELLED|CANCELED|NO|2|DROP|UNABLE)\b", upper):
        return "cancel", None
    if re.search(r"\b(RESCHEDULE|MOVE|CHANGE|LATER|EARLIER|3)\b", upper):
        time_match = re.search(r"(\d{1,2}:\d{2}|\d{1,2}\s*(?:AM|PM)|TOMORROW|NEXT\s+\w+)", upper)
        requested_slot = time_match.group(1) if time_match else None
        return "reschedule", requested_slot
    return "unknown", None


def send_appointment_reminder(
    db: Session,
    appointment: Appointment,
    channel: str,
    custom_message: str | None = None,
) -> Appointment:
    """Send an outbound SMS/WhatsApp reminder and log it for two-way tracking."""
    now = datetime.now(timezone.utc)
    visit_str = appointment.scheduled_start.strftime("%b %d at %I:%M %p")
    body = custom_message or (
        f"[CareFlow Reminder] Hi {appointment.patient_name}, your {appointment.department} visit "
        f"with {appointment.clinician_name} is on {visit_str} (Ref {appointment.confirmation_code}). "
        f"Reply CONFIRM, CANCEL, or RESCHEDULE."
    )

    appointment.reminder_channel = channel
    appointment.reminder_sent_at = now
    if appointment.status == "scheduled":
        appointment.status = "reminded"

    db.add(appointment)
    db.add(
        ReminderMessageLog(
            appointment_id=appointment.id,
            direction="outbound",
            channel=channel,
            sender_or_recipient=appointment.patient_phone,
            message_body=body,
            parsed_intent=None,
        )
    )
    db.flush()

    dispatch_n8n_event(
        db=db,
        module="appointment_scheduling",
        event_type="scheduling.reminder_sent",
        patient_id=appointment.patient_id,
        payload={
            "appointment_id": str(appointment.id),
            "confirmation_code": appointment.confirmation_code,
            "patient_name": appointment.patient_name,
            "patient_phone": appointment.patient_phone,
            "channel": channel,
            "scheduled_start": appointment.scheduled_start.isoformat(),
            "message": body,
        },
    )
    return appointment


def _match_waitlist_window(entry: WaitlistEntry, scheduled_start: datetime) -> bool:
    if entry.preferred_window == "any":
        return True
    hour = scheduled_start.hour
    if entry.preferred_window == "morning":
        return hour < 12
    if entry.preferred_window == "afternoon":
        return hour >= 12
    return True


def backfill_from_waitlist(db: Session, cancelled_appt: Appointment) -> Tuple[Appointment | None, UUID | None]:
    """Automatically fill a canceled slot from the highest-priority compatible digital waitlist entry."""
    candidates = list(
        db.scalars(
            select(WaitlistEntry)
            .where(
                WaitlistEntry.department == cancelled_appt.department,
                WaitlistEntry.status == "waiting",
            )
            .order_by(WaitlistEntry.urgency_score.desc(), WaitlistEntry.created_at.asc())
        )
    )

    chosen: WaitlistEntry | None = None
    for cand in candidates:
        clinician_ok = (
            not cand.preferred_clinician
            or cand.preferred_clinician.lower() in cancelled_appt.clinician_name.lower()
        )
        if clinician_ok and _match_waitlist_window(cand, cancelled_appt.scheduled_start):
            chosen = cand
            break

    if not chosen and candidates:
        chosen = candidates[0]

    if not chosen:
        return None, None

    new_appt = Appointment(
        patient_id=chosen.patient_id,
        patient_name=chosen.patient_name,
        patient_phone=chosen.patient_phone,
        patient_email=chosen.patient_email,
        department=cancelled_appt.department,
        clinician_id=cancelled_appt.clinician_id,
        clinician_name=cancelled_appt.clinician_name,
        visit_type=f"Waitlist Backfill ({cancelled_appt.visit_type})",
        scheduled_start=cancelled_appt.scheduled_start,
        scheduled_end=cancelled_appt.scheduled_end,
        status="backfilled",
        reminder_channel="whatsapp",
        reminder_sent_at=datetime.now(timezone.utc),
        confirmation_code=generate_confirmation_code(),
        notes=f"Auto-backfilled from waitlist (urgency {chosen.urgency_score}/10) after {cancelled_appt.confirmation_code} cancelled.",
    )
    db.add(new_appt)
    db.flush()

    visit_str = new_appt.scheduled_start.strftime("%b %d at %I:%M %p")
    offer_msg = (
        f"[CareFlow Waitlist Alert] Good news {chosen.patient_name}! An earlier "
        f"{new_appt.department} slot with {new_appt.clinician_name} opened on {visit_str} "
        f"(Ref {new_appt.confirmation_code}). You have been booked automatically—reply CONFIRM or CANCEL."
    )
    db.add(
        ReminderMessageLog(
            appointment_id=new_appt.id,
            direction="outbound",
            channel="whatsapp",
            sender_or_recipient=new_appt.patient_phone,
            message_body=offer_msg,
            parsed_intent=None,
        )
    )

    chosen.status = "booked"
    chosen.matched_appointment_id = new_appt.id
    db.add(chosen)
    db.flush()

    dispatch_n8n_event(
        db=db,
        module="appointment_scheduling",
        event_type="scheduling.waitlist_backfilled",
        patient_id=new_appt.patient_id,
        payload={
            "cancelled_appointment_id": str(cancelled_appt.id),
            "new_appointment_id": str(new_appt.id),
            "new_confirmation_code": new_appt.confirmation_code,
            "waitlist_entry_id": str(chosen.id),
            "patient_name": new_appt.patient_name,
            "department": new_appt.department,
            "urgency_score": chosen.urgency_score,
        },
    )
    return new_appt, chosen.id


def process_inbound_reply(
    db: Session,
    appointment: Appointment,
    channel: str,
    message_body: str,
) -> Dict[str, Any]:
    """Process an inbound patient SMS/WhatsApp reply, update status, and backfill if canceled."""
    intent, requested_slot = parse_patient_reply_intent(message_body)

    db.add(
        ReminderMessageLog(
            appointment_id=appointment.id,
            direction="inbound",
            channel=channel,
            sender_or_recipient=appointment.patient_phone,
            message_body=message_body,
            parsed_intent=intent,
        )
    )

    backfilled_appt: Appointment | None = None
    matched_waitlist_id: UUID | None = None

    if intent == "confirm":
        appointment.status = "confirmed"
        reply = (
            f"Thank you {appointment.patient_name}! Your appointment ({appointment.confirmation_code}) "
            f"is CONFIRMED."
        )
    elif intent == "cancel":
        appointment.status = "cancelled"
        db.add(appointment)
        db.flush()
        backfilled_appt, matched_waitlist_id = backfill_from_waitlist(db, appointment)
        if backfilled_appt:
            reply = (
                f"Your appointment ({appointment.confirmation_code}) has been cancelled. "
                f"Slot automatically backfilled to {backfilled_appt.patient_name} from the waitlist."
            )
        else:
            reply = (
                f"Your appointment ({appointment.confirmation_code}) has been cancelled. "
                f"No matching waitlist patients were waiting."
            )
    elif intent == "reschedule":
        appointment.status = "reschedule_requested"
        if requested_slot:
            appointment.notes = f"Patient requested reschedule to: {requested_slot}"
        reply = (
            f"We received your reschedule request for {appointment.confirmation_code}. "
            f"Available alternative slots are being sent via {channel.upper()}."
        )
    else:
        reply = (
            f"Sorry, we didn't recognize that reply for {appointment.confirmation_code}. "
            f"Please reply CONFIRM, CANCEL, or RESCHEDULE."
        )

    db.add(
        ReminderMessageLog(
            appointment_id=appointment.id,
            direction="outbound",
            channel=channel,
            sender_or_recipient=appointment.patient_phone,
            message_body=reply,
            parsed_intent=intent,
        )
    )
    db.add(appointment)
    db.flush()

    dispatch_n8n_event(
        db=db,
        module="appointment_scheduling",
        event_type=f"scheduling.patient_reply_{intent}",
        patient_id=appointment.patient_id,
        payload={
            "appointment_id": str(appointment.id),
            "confirmation_code": appointment.confirmation_code,
            "channel": channel,
            "inbound_message": message_body,
            "parsed_intent": intent,
            "backfilled_appointment_id": str(backfilled_appt.id) if backfilled_appt else None,
        },
    )
    return {
        "appointment": appointment,
        "parsed_intent": intent,
        "reply_message": reply,
        "backfilled_appointment": backfilled_appt,
        "matched_waitlist_id": matched_waitlist_id,
    }


def _week_bounds(target_date: date) -> Tuple[date, date]:
    start = target_date - timedelta(days=target_date.weekday())
    end = start + timedelta(days=6)
    return start, end


def get_staff_weekly_hours(db: Session, staff_id: UUID, ref_date: date) -> float:
    week_start, week_end = _week_bounds(ref_date)
    shifts = list(
        db.scalars(
            select(StaffShift).where(
                StaffShift.staff_member_id == staff_id,
                StaffShift.shift_date >= week_start,
                StaffShift.shift_date <= week_end,
            )
        )
    )
    return sum(s.hours for s in shifts)


def _shift_timestamps(shift_date: date, shift_window: str) -> Tuple[datetime, datetime]:
    start_hr, end_hr = WINDOW_HOURS[shift_window]
    start_dt = datetime.combine(shift_date, time(hour=start_hr), tzinfo=timezone.utc)
    end_date = shift_date + timedelta(days=1) if end_hr <= start_hr else shift_date
    end_dt = datetime.combine(end_date, time(hour=end_hr), tzinfo=timezone.utc)
    return start_dt, end_dt


def generate_dynamic_roster(
    db: Session,
    department: str,
    start_date: date,
    days: int = 3,
) -> Dict[str, Any]:
    """Rule-based roster builder matching predicted patient volume, certifications, and overtime limits."""
    end_date = start_date + timedelta(days=days - 1)
    forecasts = list(
        db.scalars(
            select(VolumeForecast)
            .where(
                VolumeForecast.department == department,
                VolumeForecast.forecast_date >= start_date,
                VolumeForecast.forecast_date <= end_date,
            )
            .order_by(VolumeForecast.forecast_date.asc(), VolumeForecast.shift_window.asc())
        )
    )

    if not forecasts:
        # Synthesize baseline forecasts if none exist for the requested window
        for offset in range(days):
            f_date = start_date + timedelta(days=offset)
            for window, pred in [("morning", 24), ("afternoon", 18)]:
                req_docs = max(1, math.ceil(pred / 12))
                req_nurses = max(1, math.ceil(pred / 6))
                fc = VolumeForecast(
                    department=department,
                    forecast_date=f_date,
                    shift_window=window,
                    predicted_patients=pred,
                    required_physicians=req_docs,
                    required_nurses=req_nurses,
                    required_certifications=["BLS"],
                )
                db.add(fc)
                forecasts.append(fc)
        db.flush()

    staff_pool = list(
        db.scalars(
            select(StaffMember).where(
                StaffMember.department == department,
                StaffMember.is_active.is_(True),
            )
        )
    )

    created_shifts: List[StaffShift] = []
    unfilled_gaps: List[Dict[str, Any]] = []

    for fc in forecasts:
        required_certs = set(fc.required_certifications or [])
        existing_shifts = list(
            db.scalars(
                select(StaffShift).where(
                    StaffShift.department == department,
                    StaffShift.shift_date == fc.forecast_date,
                    StaffShift.shift_window == fc.shift_window,
                )
            )
        )
        already_assigned_ids = {s.staff_member_id for s in existing_shifts}
        staff_by_id = {st.id: st for st in staff_pool}

        current_docs = sum(
            1
            for s in existing_shifts
            if staff_by_id.get(s.staff_member_id) and staff_by_id[s.staff_member_id].staff_role == "physician"
        )
        current_nurses = sum(
            1
            for s in existing_shifts
            if staff_by_id.get(s.staff_member_id) and staff_by_id[s.staff_member_id].staff_role == "nurse"
        )

        role_targets = [
            ("physician", max(0, fc.required_physicians - current_docs)),
            ("nurse", max(0, fc.required_nurses - current_nurses)),
        ]

        for role_needed, count_needed in role_targets:
            assigned_here = 0
            # Sort candidates by fewest weekly hours first for balanced utilization
            candidates = [
                st
                for st in staff_pool
                if st.staff_role == role_needed
                and st.id not in already_assigned_ids
                and required_certs.issubset(set(st.certifications or []))
            ]
            candidates.sort(key=lambda st: get_staff_weekly_hours(db, st.id, fc.forecast_date))

            for cand in candidates:
                if assigned_here >= count_needed:
                    break
                weekly_hrs = get_staff_weekly_hours(db, cand.id, fc.forecast_date)
                if weekly_hrs + 8.0 > cand.max_weekly_hours:
                    continue

                start_dt, end_dt = _shift_timestamps(fc.forecast_date, fc.shift_window)
                shift = StaffShift(
                    staff_member_id=cand.id,
                    department=department,
                    shift_date=fc.forecast_date,
                    shift_window=fc.shift_window,
                    start_time=start_dt,
                    end_time=end_dt,
                    hours=8.0,
                    status="scheduled",
                    generated_by_rule=True,
                    notes=(
                        f"Auto-rostered for {fc.predicted_patients} predicted patients; "
                        f"certs={cand.certifications}, weekly={weekly_hrs + 8.0:.0f}/{cand.max_weekly_hours}h"
                    ),
                )
                db.add(shift)
                db.flush()
                created_shifts.append(shift)
                already_assigned_ids.add(cand.id)
                assigned_here += 1

            if assigned_here < count_needed:
                unfilled_gaps.append(
                    {
                        "date": fc.forecast_date.isoformat(),
                        "shift_window": fc.shift_window,
                        "role": role_needed,
                        "shortfall": count_needed - assigned_here,
                        "reason": "Insufficient certified staff within weekly overtime limits",
                    }
                )

    dispatch_n8n_event(
        db=db,
        module="appointment_scheduling",
        event_type="scheduling.roster_generated",
        payload={
            "department": department,
            "start_date": start_date.isoformat(),
            "days": days,
            "shifts_created": len(created_shifts),
            "unfilled_gaps": len(unfilled_gaps),
        },
    )
    return {"created_shifts": created_shifts, "unfilled_gaps": unfilled_gaps}


def evaluate_swap_eligibility(
    db: Session,
    shift: StaffShift,
    requester: StaffMember,
    target: StaffMember,
) -> Dict[str, Any]:
    """Validate certifications, role compatibility, conflicts, and weekly overtime cap for a swap."""
    same_role = requester.staff_role == target.staff_role
    same_dept = target.department == shift.department
    req_certs = set(requester.certifications or [])
    target_certs = set(target.certifications or [])
    certs_ok = req_certs.issubset(target_certs) or len(target_certs.intersection(req_certs)) > 0

    weekly_hrs = get_staff_weekly_hours(db, target.id, shift.shift_date)
    overtime_ok = (weekly_hrs + shift.hours) <= target.max_weekly_hours

    conflict = db.scalar(
        select(StaffShift).where(
            StaffShift.staff_member_id == target.id,
            StaffShift.shift_date == shift.shift_date,
            StaffShift.shift_window == shift.shift_window,
        )
    )
    no_conflict = conflict is None

    eligible = same_role and same_dept and certs_ok and overtime_ok and no_conflict
    return {
        "eligible": eligible,
        "same_role": same_role,
        "same_department": same_dept,
        "certifications_compatible": certs_ok,
        "target_weekly_hours_after_swap": weekly_hrs + shift.hours,
        "target_max_weekly_hours": target.max_weekly_hours,
        "within_overtime_limit": overtime_ok,
        "no_schedule_conflict": no_conflict,
    }
