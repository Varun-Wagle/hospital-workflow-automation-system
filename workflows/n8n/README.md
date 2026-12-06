# n8n Workflows — Hospital Workflow Automation System

## Importing into n8n
1. Ensure Docker services are running (`docker compose up -d`).
2. Open n8n at `http://localhost:5678`.
3. Click **Add Workflow -> Import from File** and select any workflow from `workflows/n8n/` (mounted inside the container at `/home/node/.n8n-workflows/`):
   - **Module 1**: `module1_patient_intake_workflow.json` -> Webhook `http://localhost:5678/webhook/patient-intake`
   - **Module 2**: `module2_appointment_scheduling_workflow.json` -> Webhook `http://localhost:5678/webhook/appointment-scheduling`
   - **Module 3**: `module3_revenue_cycle_workflow.json` -> Webhook `http://localhost:5678/webhook/revenue-cycle`
   - **Module 4**: `module4_clinical_triage_workflow.json` -> Webhook `http://localhost:5678/webhook/clinical-triage`
   - **Module 5**: `module5_facility_operations_workflow.json` -> Webhook `http://localhost:5678/webhook/facility-operations`
4. Toggle each imported workflow **Active** / **Published**.

## Event Types Emitted by FastAPI
### Module 1 (`patient_intake`)
- `intake.invite_created`, `intake.pre_checkin_submitted`, `intake.ocr_scanned`, `intake.ocr_verified`, `intake.status_checked_in`

### Module 2 (`appointment_scheduling`)
- `scheduling.appointment_created`, `scheduling.reminder_sent`, `scheduling.patient_reply_confirm`, `scheduling.patient_reply_cancel`, `scheduling.patient_reply_reschedule`, `scheduling.waitlist_backfilled`, `scheduling.roster_generated`, `scheduling.shift_swap_requested`, `scheduling.shift_swap_approved`, `scheduling.shift_swap_rejected`

### Module 3 (`revenue_cycle`)
- `billing.eligibility_verified`, `billing.claim_scrubbed`, `billing.claim_submitted`, `billing.prior_auth_submitted`, `billing.prior_auth_polled`

### Module 4 (`clinical_triage`)
- `clinical.soap_drafted`, `clinical.note_signed`, `clinical.critical_lab_alert`, `clinical.abnormal_lab_flagged`, `clinical.normal_lab_routed`, `clinical.lab_acknowledged`

### Module 5 (`facility_operations`)
- `operations.po_auto_triggered`, `operations.po_received`, `operations.discharge_housekeeping_triggered`, `operations.bed_ready`, `operations.compliance_logged`, `operations.compliance_excursion`
