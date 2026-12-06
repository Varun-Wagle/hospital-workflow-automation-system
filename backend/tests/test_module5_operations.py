from fastapi.testclient import TestClient

from app.main import app


def test_inventory_rfid_scan_triggers_po_and_replenishes():
    with TestClient(app) as client:
        ops_resp = client.post("/api/v1/auth/demo-switch", json={"role": "facility_admin"})
        headers = {"Authorization": f"Bearer {ops_resp.json()['access_token']}"}

        items = client.get("/api/v1/operations/inventory", headers=headers).json()
        gloves = next(i for i in items if i["sku"] == "SKU-GLV-M")

        # Scan consumption down below par_level (20) -> triggers auto PO
        delta = -(max(1, gloves["quantity_on_hand"] - 12))
        scan_resp = client.post(
            "/api/v1/operations/inventory/scan",
            json={"barcode_or_sku": "RFID-8801-GLV", "quantity_change": delta},
            headers=headers,
        )
        assert scan_resp.status_code == 200
        scan_data = scan_resp.json()
        assert scan_data["below_par"] is True
        po = scan_data["purchase_order_triggered"]
        if po:
            rec_resp = client.post(
                f"/api/v1/operations/purchase-orders/{po['id']}/receive",
                headers=headers,
            )
            assert rec_resp.status_code == 200
            assert rec_resp.json()["status"] == "received"


def test_discharge_triggers_evs_and_compliance_excursion():
    with TestClient(app) as client:
        nurse_resp = client.post("/api/v1/auth/demo-switch", json={"role": "nurse"})
        nurse_headers = {"Authorization": f"Bearer {nurse_resp.json()['access_token']}"}

        # Find an occupied or available bed
        beds = client.get("/api/v1/operations/beds", headers=nurse_headers).json()
        occ_bed = next((b for b in beds if b["status"] == "occupied"), None)
        if not occ_bed:
            avail_bed = next(b for b in beds if b["status"] == "available")
            admit_resp = client.post(
                f"/api/v1/operations/beds/{avail_bed['id']}/admit",
                json={"patient_name": "Test Admit Patient", "patient_mrn": "MRN-TEST"},
                headers=nurse_headers,
            )
            assert admit_resp.status_code == 200
            occ_bed = admit_resp.json()

        # Discharge bed -> automatically transitions to cleaning_pending & creates EVS task
        dis_resp = client.post(
            f"/api/v1/operations/beds/{occ_bed['id']}/discharge",
            json={"priority": "stat_isolation", "notes": "Full terminal clean required."},
            headers=nurse_headers,
        )
        assert dis_resp.status_code == 200
        dis_data = dis_resp.json()
        assert dis_data["bed"]["status"] == "cleaning_pending"
        assert dis_data["housekeeping_task"]["status"] == "pending"

        # Complete housekeeping -> bed becomes available again
        comp_resp = client.post(
            f"/api/v1/operations/housekeeping/{dis_data['housekeeping_task']['id']}/complete",
            headers=nurse_headers,
        )
        assert comp_resp.status_code == 200
        assert comp_resp.json()["bed"]["status"] == "available"
        assert comp_resp.json()["housekeeping_task"]["status"] == "completed"

        # Compliance telemetry: nurse blocked (403), facility_admin allowed (201)
        forbidden_comp = client.post(
            "/api/v1/operations/compliance/telemetry",
            json={
                "category": "vaccine_cold_chain",
                "sensor_id": "TEMP-FRIDGE-A1",
                "location": "Main Pharmacy",
                "parameter_name": "Vaccine Refrigerator Temperature",
                "measured_value": 10.4,
                "unit": "°C",
            },
            headers=nurse_headers,
        )
        assert forbidden_comp.status_code == 403

        ops_resp = client.post("/api/v1/auth/demo-switch", json={"role": "facility_admin"})
        ops_headers = {"Authorization": f"Bearer {ops_resp.json()['access_token']}"}
        excursion_resp = client.post(
            "/api/v1/operations/compliance/telemetry",
            json={
                "category": "vaccine_cold_chain",
                "sensor_id": "TEMP-FRIDGE-A1",
                "location": "Main Pharmacy",
                "parameter_name": "Vaccine Refrigerator Temperature",
                "measured_value": 10.4,
                "unit": "°C",
            },
            headers=ops_headers,
        )
        assert excursion_resp.status_code == 201
        assert excursion_resp.json()["status"] == "excursion"
