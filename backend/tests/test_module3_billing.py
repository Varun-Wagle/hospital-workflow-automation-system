from fastapi.testclient import TestClient

from app.main import app


def test_eligibility_48h_sweep_and_inactive_flag():
    with TestClient(app) as client:
        bill_resp = client.post("/api/v1/auth/demo-switch", json={"role": "billing_specialist"})
        assert bill_resp.status_code == 200
        headers = {"Authorization": f"Bearer {bill_resp.json()['access_token']}"}

        # 1. Run single active eligibility check
        active_resp = client.post(
            "/api/v1/billing/eligibility/verify",
            json={
                "patient_name": "Jordan Taylor",
                "payer_name": "BlueCross BlueShield of Texas",
                "member_id": "BCB99482710",
                "verification_window": "48h_auto",
            },
            headers=headers,
        )
        assert active_resp.status_code == 201
        assert active_resp.json()["coverage_active"] is True
        assert active_resp.json()["status"] == "verified_active"

        # 2. Run inactive member check (suffix 999)
        inactive_resp = client.post(
            "/api/v1/billing/eligibility/verify",
            json={
                "patient_name": "Test Inactive",
                "payer_name": "UnitedHealthcare",
                "member_id": "UHC000999",
            },
            headers=headers,
        )
        assert inactive_resp.status_code == 201
        assert inactive_resp.json()["coverage_active"] is False
        assert inactive_resp.json()["status"] == "inactive_coverage"

        # 3. 48h sweep endpoint works
        sweep_resp = client.post("/api/v1/billing/eligibility/sweep-48h", headers=headers)
        assert sweep_resp.status_code == 200


def test_ai_coding_claim_scrubbing_and_prior_auth():
    with TestClient(app) as client:
        bill_resp = client.post("/api/v1/auth/demo-switch", json={"role": "billing_specialist"})
        headers = {"Authorization": f"Bearer {bill_resp.json()['access_token']}"}

        # Front desk should NOT have permission to create/submit claims
        fd_resp = client.post("/api/v1/auth/demo-switch", json={"role": "front_desk"})
        fd_headers = {"Authorization": f"Bearer {fd_resp.json()['access_token']}"}
        forbidden_claims = client.get("/api/v1/billing/claims", headers=fd_headers)
        assert forbidden_claims.status_code == 403

        # 1. AI Coding suggestion
        coding_resp = client.post(
            "/api/v1/billing/coding/suggest",
            json={
                "clinical_notes": "Patient evaluated for right knee pain and hypertension; ordered right knee MRI without contrast.",
                "visit_type": "Outpatient Consultation",
                "department": "Orthopedics",
            },
            headers=headers,
        )
        assert coding_resp.status_code == 200
        codes = coding_resp.json()
        icd_set = {c["code"] for c in codes["icd10_codes"]}
        cpt_set = {c["code"] for c in codes["cpt_codes"]}
        assert "M25.561" in icd_set
        assert "73721" in cpt_set

        # 2. Create claim with missing Modifier -25 -> caught by scrubber
        bad_claim_resp = client.post(
            "/api/v1/billing/claims",
            json={
                "patient_name": "Liam O'Connor",
                "payer_name": "Aetna PPO",
                "member_id": "AET112233",
                "clinical_notes": "Hypertension follow-up with same-day routine ECG evaluation for intermittent palpitations.",
                "auto_code_from_notes": False,
                "icd10_codes": [{"code": "I10", "description": "Essential hypertension", "confidence": 0.95}],
                "cpt_codes": [
                    {"code": "99214", "description": "E/M Level 4", "modifiers": [], "units": 1, "charge": 165.0},
                    {"code": "93000", "description": "ECG", "modifiers": [], "units": 1, "charge": 85.0},
                ],
            },
            headers=headers,
        )
        assert bad_claim_resp.status_code == 201
        bad_claim = bad_claim_resp.json()
        assert bad_claim["status"] == "scrub_failed"
        assert any(i["code"] == "MISSING_MODIFIER_25" for i in bad_claim["scrub_issues"])

        # Submitting scrub_failed claim must fail with 422
        sub_fail = client.post(f"/api/v1/billing/claims/{bad_claim['id']}/submit", headers=headers)
        assert sub_fail.status_code == 422

        # Auto-fix adds -25 and makes claim clean
        fix_resp = client.post(f"/api/v1/billing/claims/{bad_claim['id']}/auto-fix", headers=headers)
        assert fix_resp.status_code == 200
        assert fix_resp.json()["status"] == "ready_to_submit"

        sub_ok = client.post(f"/api/v1/billing/claims/{bad_claim['id']}/submit", headers=headers)
        assert sub_ok.status_code == 200
        assert sub_ok.json()["status"] == "submitted"

        # 3. Prior Authorization submission + polling progression
        pa_resp = client.post(
            "/api/v1/billing/prior-auths",
            json={
                "patient_name": "Aria Montgomery",
                "payer_name": "BlueCross PPO",
                "member_id": "BCB778899",
                "procedure_name": "MRI Right Knee Without Contrast",
                "cpt_code": "73721",
                "icd10_code": "M25.561",
                "clinical_justification": "Persistent medial knee locking and effusion unresponsive to 6 weeks of conservative therapy.",
            },
            headers=headers,
        )
        assert pa_resp.status_code == 201
        pa_id = pa_resp.json()["id"]

        poll1 = client.post(f"/api/v1/billing/prior-auths/{pa_id}/poll", headers=headers)
        assert poll1.status_code == 200
        assert poll1.json()["status"] == "pending_payer"

        poll2 = client.post(f"/api/v1/billing/prior-auths/{pa_id}/poll", headers=headers)
        assert poll2.status_code == 200
        assert poll2.json()["status"] == "approved"
        assert poll2.json()["payer_auth_number"].startswith("AUTH-")
