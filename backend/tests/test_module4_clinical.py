from fastapi.testclient import TestClient

from app.main import app


def test_ambient_scribing_and_physician_signoff_rbac():
    with TestClient(app) as client:
        nurse_resp = client.post("/api/v1/auth/demo-switch", json={"role": "nurse"})
        nurse_headers = {"Authorization": f"Bearer {nurse_resp.json()['access_token']}"}

        # Billing specialist should be blocked from viewing clinical notes
        bill_resp = client.post("/api/v1/auth/demo-switch", json={"role": "billing_specialist"})
        bill_headers = {"Authorization": f"Bearer {bill_resp.json()['access_token']}"}
        assert client.get("/api/v1/clinical/notes", headers=bill_headers).status_code == 403

        # 1. Nurse/Clinician creates ambient SOAP draft from speech transcript
        scribe_resp = client.post(
            "/api/v1/clinical/notes/ambient-scribe",
            json={
                "patient_name": "Aria Montgomery",
                "department": "Orthopedics",
                "encounter_type": "outpatient_consult",
                "clinician_name": "Dr. Sarah Patel, MD",
                "transcript": (
                    "Patient Aria Montgomery reports right knee pain after twisting during a run. "
                    "Vitals show BP 122/78, heart rate 72, SpO2 99%. "
                    "Physical exam shows mild medial joint line tenderness without instability. "
                    "Assessment is right knee sprain, likely mild MCL strain. "
                    "Plan is to prescribe ibuprofen 400 mg as needed, order knee MRI if pain persists, and follow up in 2 weeks."
                ),
            },
            headers=nurse_headers,
        )
        assert scribe_resp.status_code == 201
        note = scribe_resp.json()
        assert note["status"] == "pending_review"
        assert note["vitals"].get("blood_pressure") == "122/78 mmHg"
        assert "discharge_summary" in note and note["discharge_summary"]["patient_name"] == "Aria Montgomery"

        # Nurse cannot sign off clinical note (requires physician/super_admin)
        nurse_sign = client.post(f"/api/v1/clinical/notes/{note['id']}/sign", headers=nurse_headers)
        assert nurse_sign.status_code == 403

        # Physician signs off note
        doc_resp = client.post("/api/v1/auth/demo-switch", json={"role": "physician"})
        doc_headers = {"Authorization": f"Bearer {doc_resp.json()['access_token']}"}
        sign_resp = client.post(f"/api/v1/clinical/notes/{note['id']}/sign", headers=doc_headers)
        assert sign_resp.status_code == 200
        assert sign_resp.json()["status"] == "signed"
        assert sign_resp.json()["signed_by_name"] is not None


def test_lab_routing_critical_alert_vs_normal_portal():
    with TestClient(app) as client:
        doc_resp = client.post("/api/v1/auth/demo-switch", json={"role": "physician"})
        doc_headers = {"Authorization": f"Bearer {doc_resp.json()['access_token']}"}

        # 1. Ingest Normal Glucose -> auto-routed to patient portal with plain-language explanation
        normal_resp = client.post(
            "/api/v1/clinical/labs/ingest",
            json={
                "patient_name": "Jordan Taylor",
                "patient_email": "jordan.taylor@example.com",
                "test_name": "Glucose",
                "value": 96.0,
                "unit": "mg/dL",
            },
            headers=doc_headers,
        )
        assert normal_resp.status_code == 201
        norm = normal_resp.json()
        assert norm["severity"] == "normal"
        assert norm["routing_destination"] == "patient_portal"
        assert norm["portal_released"] is True
        assert "healthy reference range" in norm["plain_language_summary"].lower()

        # 2. Ingest Critical Potassium (6.6 mmol/L) -> held from portal, routed to physician alert queue
        crit_resp = client.post(
            "/api/v1/clinical/labs/ingest",
            json={
                "patient_name": "Jordan Taylor",
                "patient_email": "jordan.taylor@example.com",
                "test_name": "Potassium",
                "value": 6.6,
                "unit": "mmol/L",
            },
            headers=doc_headers,
        )
        assert crit_resp.status_code == 201
        crit = crit_resp.json()
        assert crit["severity"] == "critical"
        assert crit["routing_destination"] == "physician_alert_queue"
        assert crit["portal_released"] is False

        # Patient role sees normal result but NOT unacknowledged critical result
        pat_resp = client.post("/api/v1/auth/demo-switch", json={"role": "patient"})
        pat_headers = {"Authorization": f"Bearer {pat_resp.json()['access_token']}"}
        pat_labs = client.get("/api/v1/clinical/labs", headers=pat_headers).json()
        pat_ids = {l["id"] for l in pat_labs}
        assert norm["id"] in pat_ids
        assert crit["id"] not in pat_ids

        # Physician acknowledges critical alert
        ack_resp = client.post(
            f"/api/v1/clinical/labs/{crit['id']}/acknowledge",
            json={
                "clinical_action_note": "Ordered stat repeat BMP, ECG, and IV calcium gluconate.",
                "release_to_portal": False,
            },
            headers=doc_headers,
        )
        assert ack_resp.status_code == 200
        assert ack_resp.json()["critical_acknowledged"] is True
