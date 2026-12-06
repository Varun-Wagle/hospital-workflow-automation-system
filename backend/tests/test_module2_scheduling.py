from datetime import date, datetime, timedelta, timezone
from fastapi.testclient import TestClient

from app.main import app


def test_two_way_reminder_and_waitlist_backfill():
    with TestClient(app) as client:
        fd_resp = client.post("/api/v1/auth/demo-switch", json={"role": "front_desk"})
        assert fd_resp.status_code == 200
        headers = {"Authorization": f"Bearer {fd_resp.json()['access_token']}"}

        # 1. Create an appointment + matching waitlist patient in Dermatology
        start = (datetime.now(timezone.utc) + timedelta(days=2)).replace(
            hour=10, minute=0, second=0, microsecond=0
        )
        appt_resp = client.post(
            "/api/v1/scheduling/appointments",
            json={
                "patient_name": "Clara Oswald",
                "patient_phone": "+1-555-0301",
                "department": "Dermatology",
                "clinician_name": "Dr. Nora Lin, MD",
                "visit_type": "Skin Screening",
                "scheduled_start": start.isoformat(),
                "scheduled_end": (start + timedelta(minutes=30)).isoformat(),
                "reminder_channel": "whatsapp",
            },
            headers=headers,
        )
        assert appt_resp.status_code == 201
        appt_id = appt_resp.json()["id"]

        wait_resp = client.post(
            "/api/v1/scheduling/waitlist",
            json={
                "patient_name": "Ethan Hunt",
                "patient_phone": "+1-555-0302",
                "department": "Dermatology",
                "preferred_window": "morning",
                "urgency_score": 10,
            },
            headers=headers,
        )
        assert wait_resp.status_code == 201
        wait_id = wait_resp.json()["id"]

        # 2. Send WhatsApp reminder
        rem_resp = client.post(
            f"/api/v1/scheduling/appointments/{appt_id}/send-reminder",
            json={"channel": "whatsapp"},
            headers=headers,
        )
        assert rem_resp.status_code == 200
        assert rem_resp.json()["status"] == "reminded"

        # 3. Patient replies CANCEL -> automatically backfills Ethan Hunt
        reply_resp = client.post(
            "/api/v1/scheduling/appointments/inbound-reply",
            json={
                "appointment_id": appt_id,
                "channel": "whatsapp",
                "message_body": "CANCEL",
            },
        )
        assert reply_resp.status_code == 200
        body = reply_resp.json()
        assert body["parsed_intent"] == "cancel"
        assert body["appointment"]["status"] == "cancelled"
        assert body["backfilled_appointment"] is not None
        assert body["backfilled_appointment"]["patient_name"] == "Ethan Hunt"
        assert body["backfilled_appointment"]["status"] == "backfilled"
        assert body["matched_waitlist_id"] == wait_id


def test_dynamic_rostering_and_shift_swap_approval():
    with TestClient(app) as client:
        admin_resp = client.post("/api/v1/auth/demo-switch", json={"role": "facility_admin"})
        assert admin_resp.status_code == 200
        admin_headers = {"Authorization": f"Bearer {admin_resp.json()['access_token']}"}

        # 1. Generate dynamic roster for Internal Medicine (idempotent across runs)
        target_date = (date.today() + timedelta(days=5)).isoformat()
        roster_resp = client.post(
            "/api/v1/scheduling/roster/generate",
            json={
                "department": "Internal Medicine",
                "start_date": target_date,
                "days": 2,
            },
            headers=admin_headers,
        )
        assert roster_resp.status_code == 200
        im_shifts = client.get(
            "/api/v1/scheduling/shifts?department=Internal%20Medicine",
            headers=admin_headers,
        )
        assert im_shifts.status_code == 200
        assert any(s["shift_date"] == target_date for s in im_shifts.json())

        # 2. Ensure a low-volume future week forecast + roster in Emergency & Urgent Care so repeat runs always have free swap candidates
        future_week_date = (date.today() + timedelta(days=21)).isoformat()
        client.post(
            "/api/v1/scheduling/forecasts",
            json={
                "department": "Emergency & Urgent Care",
                "forecast_date": future_week_date,
                "shift_window": "morning",
                "predicted_patients": 6,
                "required_certifications": ["BLS"],
            },
            headers=admin_headers,
        )
        client.post(
            "/api/v1/scheduling/roster/generate",
            json={
                "department": "Emergency & Urgent Care",
                "start_date": future_week_date,
                "days": 1,
            },
            headers=admin_headers,
        )

        shifts_resp = client.get(
            "/api/v1/scheduling/shifts?department=Emergency%20%26%20Urgent%20Care",
            headers=admin_headers,
        )
        assert shifts_resp.status_code == 200
        all_shifts = shifts_resp.json()
        staff_resp = client.get(
            f"/api/v1/scheduling/staff?department=Emergency%20%26%20Urgent%20Care&reference_date={future_week_date}",
            headers=admin_headers,
        )
        all_nurses = [st for st in staff_resp.json() if st["staff_role"] == "nurse"]

        nurse_shift = None
        other_nurse = None
        for s in all_shifts:
            if (
                s["shift_date"] >= future_week_date
                and s["staff_role"] == "nurse"
                and s["status"] in {"scheduled", "swapped"}
            ):
                busy_ids = {
                    sh["staff_member_id"]
                    for sh in all_shifts
                    if sh["shift_date"] == s["shift_date"] and sh["shift_window"] == s["shift_window"]
                }
                cand = next(
                    (
                        n
                        for n in all_nurses
                        if n["id"] not in busy_ids
                        and (n["assigned_weekly_hours"] + s["hours"]) <= n["max_weekly_hours"]
                    ),
                    None,
                )
                if cand:
                    nurse_shift = s
                    other_nurse = cand
                    break
        assert nurse_shift is not None
        assert other_nurse is not None

        # 3. Request swap as nurse
        nurse_auth = client.post("/api/v1/auth/demo-switch", json={"role": "nurse"})
        nurse_headers = {"Authorization": f"Bearer {nurse_auth.json()['access_token']}"}

        swap_resp = client.post(
            "/api/v1/scheduling/shift-swaps",
            json={
                "shift_id": nurse_shift["id"],
                "target_staff_id": other_nurse["id"],
                "reason": "Family medical appointment",
            },
            headers=nurse_headers,
        )
        assert swap_resp.status_code == 201
        swap = swap_resp.json()
        assert swap["status"] == "pending_approval"

        # Nurse cannot self-approve swap
        forbidden_approve = client.post(
            f"/api/v1/scheduling/shift-swaps/{swap['id']}/review",
            json={"decision": "approved"},
            headers=nurse_headers,
        )
        assert forbidden_approve.status_code == 403

        # Facility Admin approves swap
        approve_resp = client.post(
            f"/api/v1/scheduling/shift-swaps/{swap['id']}/review",
            json={"decision": "approved", "review_notes": "Coverage and certifications verified."},
            headers=admin_headers,
        )
        assert approve_resp.status_code == 200
        assert approve_resp.json()["status"] == "approved"
