from fastapi.testclient import TestClient

from app.main import app


def test_live_dashboard_rbac_scoping():
    with TestClient(app) as client:
        # 1. Front desk should see intake/scheduling/eligibility, but NOT clinical notes or n8n audit telemetry
        fd_resp = client.post("/api/v1/auth/demo-switch", json={"role": "front_desk"})
        fd_headers = {"Authorization": f"Bearer {fd_resp.json()['access_token']}"}
        fd_dash = client.get("/api/v1/dashboard/live", headers=fd_headers)
        assert fd_dash.status_code == 200
        fd_data = fd_dash.json()
        assert fd_data["modules"]["intake"]["authorized"] is True
        assert fd_data["modules"]["clinical"]["authorized"] is False
        assert fd_data["modules"]["billing"]["can_view_claims"] is False
        assert fd_data["n8n_telemetry"]["authorized"] is False

        # 2. Super Admin (CMIO) sees all 5 modules + full n8n telemetry
        admin_resp = client.post("/api/v1/auth/demo-switch", json={"role": "super_admin"})
        admin_headers = {"Authorization": f"Bearer {admin_resp.json()['access_token']}"}
        admin_dash = client.get("/api/v1/dashboard/live", headers=admin_headers)
        assert admin_dash.status_code == 200
        admin_data = admin_dash.json()
        for mod_key in ["intake", "scheduling", "billing", "clinical", "operations"]:
            assert admin_data["modules"][mod_key]["authorized"] is True
        assert admin_data["n8n_telemetry"]["authorized"] is True
        assert admin_data["n8n_telemetry"]["total_events"] >= 1
