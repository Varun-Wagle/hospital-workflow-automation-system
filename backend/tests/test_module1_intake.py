from fastapi.testclient import TestClient

from app.main import app
from app.services.ocr_service import generate_sample_card_png


def test_health_and_seeded_auth_rbac():
    with TestClient(app) as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

        # Front desk role should have medical_history masked
        fd_resp = client.post("/api/v1/auth/demo-switch", json={"role": "front_desk"})
        assert fd_resp.status_code == 200
        fd_token = fd_resp.json()["access_token"]

        sessions_resp = client.get(
            "/api/v1/intake/sessions",
            headers={"Authorization": f"Bearer {fd_token}"},
        )
        assert sessions_resp.status_code == 200
        sessions = sessions_resp.json()
        assert len(sessions) >= 1

        pre_checked = next((s for s in sessions if s["patient_id"] is not None), None)
        assert pre_checked is not None

        detail_fd = client.get(
            f"/api/v1/intake/sessions/{pre_checked['id']}",
            headers={"Authorization": f"Bearer {fd_token}"},
        )
        assert detail_fd.status_code == 200
        fd_data = detail_fd.json()
        assert "medical_history" in fd_data["restricted_sections"]
        assert fd_data["patient"]["medical_history"] is None

        # Nurse role should see medical_history but have insurance masked
        nurse_resp = client.post("/api/v1/auth/demo-switch", json={"role": "nurse"})
        assert nurse_resp.status_code == 200
        nurse_token = nurse_resp.json()["access_token"]

        detail_nurse = client.get(
            f"/api/v1/intake/sessions/{pre_checked['id']}",
            headers={"Authorization": f"Bearer {nurse_token}"},
        )
        assert detail_nurse.status_code == 200
        nurse_data = detail_nurse.json()
        assert nurse_data["patient"]["medical_history"] is not None
        assert "insurance_policies" in nurse_data["restricted_sections"]


def test_pre_checkin_and_ocr_end_to_end():
    with TestClient(app) as client:
        fd_resp = client.post("/api/v1/auth/demo-switch", json={"role": "front_desk"})
        fd_token = fd_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {fd_token}"}

        # 1. Create invite
        invite_resp = client.post(
            "/api/v1/intake/invites",
            json={
                "patient_name_hint": "Aria Montgomery",
                "patient_phone_hint": "+1-555-0182",
                "patient_email_hint": "aria.m@example.com",
                "department": "Orthopedics",
                "visit_type": "New Patient",
            },
            headers=headers,
        )
        assert invite_resp.status_code == 201
        invite_token = invite_resp.json()["invite_token"]
        session_id = invite_resp.json()["id"]

        # 2. Lookup invite publicly
        lookup = client.get(f"/api/v1/intake/pre-checkin/{invite_token}")
        assert lookup.status_code == 200
        assert lookup.json()["department"] == "Orthopedics"

        # 3. Submit digital pre-check-in
        submit_resp = client.post(
            "/api/v1/intake/pre-checkin/submit",
            json={
                "invite_token": invite_token,
                "department": "Orthopedics",
                "visit_type": "New Patient",
                "demographics": {
                    "first_name": "Aria",
                    "last_name": "Montgomery",
                    "date_of_birth": "1992-08-14",
                    "gender": "female",
                    "phone": "+1-555-0182",
                    "email": "aria.m@example.com",
                    "preferred_language": "English",
                    "address_line1": "742 Evergreen Terrace",
                    "city": "Austin",
                    "state": "TX",
                    "postal_code": "78702",
                    "emergency_contact_name": "Ezra Fitz",
                    "emergency_contact_relation": "Partner",
                    "emergency_contact_phone": "+1-555-0183",
                },
                "medical_history": {
                    "allergies": [{"substance": "Latex", "reaction": "Rash", "severity": "moderate"}],
                    "medications": [{"name": "Ibuprofen", "dosage": "400mg", "frequency": "PRN"}],
                    "chronic_conditions": ["Asthma"],
                    "surgical_history": [],
                    "family_history": [],
                    "smoking_status": "never",
                    "alcohol_use": "none",
                    "reason_for_visit": "Right knee sprain evaluation",
                    "pain_level": 4,
                },
                "consents": [
                    {
                        "consent_type": "hipaa_privacy",
                        "accepted": True,
                        "signer_name": "Aria Montgomery",
                        "signature_data_url": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
                    }
                ],
            },
        )
        assert submit_resp.status_code == 201
        submitted = submit_resp.json()
        assert submitted["ehr_sync_status"] == "synced"
        assert submitted["status"] == "pre_checked_in"

        # 4. Run real RapidOCR on generated sample insurance card PNG
        png_bytes = generate_sample_card_png("insurance_card_front")
        scan_resp = client.post(
            "/api/v1/intake/ocr/scan",
            data={"document_type": "insurance_card_front", "intake_session_id": session_id},
            files={"file": ("sample_insurance.png", png_bytes, "image/png")},
            headers=headers,
        )
        assert scan_resp.status_code == 201
        scan_data = scan_resp.json()
        assert scan_data["ocr_engine"] == "rapidocr-onnxruntime"
        assert "BCB99482710" in scan_data["raw_text"]
        assert scan_data["extracted_fields"].get("member_id") == "BCB99482710"

        # 5. Verify OCR and apply to patient EHR
        verify_resp = client.post(
            f"/api/v1/intake/ocr/{scan_data['id']}/verify",
            json={
                "verified_fields": scan_data["extracted_fields"],
                "apply_to_patient": True,
                "intake_session_id": session_id,
            },
            headers=headers,
        )
        assert verify_resp.status_code == 200
        assert verify_resp.json()["verification_status"] == "verified"

        # 6. Check in patient
        checkin_resp = client.patch(
            f"/api/v1/intake/sessions/{session_id}/status",
            json={"status": "checked_in", "notes": "ID and insurance verified at desk."},
            headers=headers,
        )
        assert checkin_resp.status_code == 200
        assert checkin_resp.json()["status"] == "checked_in"
