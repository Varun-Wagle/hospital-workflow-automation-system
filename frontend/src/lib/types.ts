export interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
  department: string;
  is_active: boolean;
}

export interface RolePolicy {
  role: string;
  display_name: string;
  authority_level: number;
  description: string;
  can_view_demographics: boolean;
  can_view_medical_history: boolean;
  can_view_insurance: boolean;
  can_view_consent_signatures: boolean;
  can_view_ocr_raw: boolean;
  can_view_audit_logs: boolean;
  can_manage_intake: boolean;
  can_verify_ocr: boolean;
  can_manage_appointments: boolean;
  can_manage_roster: boolean;
  can_approve_shift_swaps: boolean;
  can_verify_eligibility: boolean;
  can_manage_claims: boolean;
  can_manage_prior_auth: boolean;
  can_view_clinical_notes: boolean;
  can_sign_clinical_notes: boolean;
  can_manage_lab_routing: boolean;
  can_manage_inventory: boolean;
  can_manage_bed_discharge: boolean;
  can_manage_facility_compliance: boolean;
  can_manage_policies: boolean;
  updated_at: string;
}

export interface AuthSession {
  access_token: string;
  token_type: string;
  user: User;
  policy: RolePolicy;
}

export interface AllergyItem {
  substance: string;
  reaction: string;
  severity: string;
}

export interface MedicationItem {
  name: string;
  dosage: string;
  frequency: string;
}

export interface SurgicalHistoryItem {
  procedure: string;
  year: string;
}

export interface MedicalHistory {
  id?: string;
  patient_id?: string;
  allergies: AllergyItem[];
  medications: MedicationItem[];
  chronic_conditions: string[];
  surgical_history: SurgicalHistoryItem[];
  family_history: string[];
  smoking_status: string;
  alcohol_use: string;
  reason_for_visit: string;
  pain_level: number;
  notes?: string | null;
  updated_at?: string;
}

export interface InsurancePolicy {
  id?: string;
  patient_id?: string;
  payer_name: string;
  member_id: string;
  group_number?: string | null;
  plan_type?: string | null;
  policy_holder_name?: string | null;
  policy_holder_dob?: string | null;
  relationship_to_insured: string;
  rx_bin?: string | null;
  rx_pcn?: string | null;
  copay_primary?: string | null;
  copay_specialist?: string | null;
  effective_date?: string | null;
  verification_status?: string;
  is_primary: boolean;
}

export interface ConsentRecord {
  id: string;
  patient_id: string;
  intake_session_id?: string | null;
  consent_type: string;
  accepted: boolean;
  signer_name: string;
  signature_data_url: string;
  signed_at: string;
  ip_address?: string | null;
}

export interface PatientRecord {
  id: string;
  mrn: string;
  first_name: string;
  last_name: string;
  date_of_birth?: string | null;
  gender: string;
  phone: string;
  email?: string | null;
  preferred_language: string;
  address_line1: string;
  address_line2?: string | null;
  city?: string | null;
  state?: string | null;
  postal_code?: string | null;
  emergency_contact_name: string;
  emergency_contact_relation: string;
  emergency_contact_phone: string;
  ssn_last4?: string | null;
  primary_care_physician?: string | null;
  ehr_sync_status: string;
  ehr_external_id?: string | null;
  ehr_fhir_bundle?: Record<string, unknown> | null;
  medical_history?: MedicalHistory | null;
  insurance_policies: InsurancePolicy[];
  consent_records: ConsentRecord[];
  restricted_sections: string[];
  created_at: string;
  updated_at: string;
}

export interface OCRScanRecord {
  id: string;
  intake_session_id?: string | null;
  patient_id?: string | null;
  document_type: string;
  image_filename: string;
  ocr_engine: string;
  raw_text: string;
  extracted_fields: Record<string, string>;
  field_confidences: Record<string, number>;
  average_confidence: number;
  needs_manual_review: boolean;
  verification_status: string;
  verified_fields?: Record<string, string> | null;
  verified_at?: string | null;
  created_at: string;
}

export interface IntakeSessionSummary {
  id: string;
  invite_token: string;
  patient_id?: string | null;
  mrn?: string | null;
  patient_name: string;
  patient_phone: string;
  department: string;
  visit_type: string;
  assigned_clinician?: string | null;
  scheduled_visit_at?: string | null;
  status: string;
  ehr_sync_status?: string | null;
  ocr_scan_count: number;
  consent_count: number;
  pre_checkin_submitted_at?: string | null;
  checked_in_at?: string | null;
  created_at: string;
}

export interface IntakeSessionDetail {
  id: string;
  invite_token: string;
  patient_name_hint: string;
  patient_phone_hint: string;
  patient_email_hint?: string | null;
  department: string;
  visit_type: string;
  assigned_clinician?: string | null;
  scheduled_visit_at?: string | null;
  status: string;
  pre_checkin_submitted_at?: string | null;
  checked_in_at?: string | null;
  ehr_synced_at?: string | null;
  notes?: string | null;
  patient?: PatientRecord | null;
  ocr_scans: OCRScanRecord[];
  restricted_sections: string[];
  created_at: string;
  updated_at: string;
}

export interface WorkflowEvent {
  id: string;
  module: string;
  event_type: string;
  intake_session_id?: string | null;
  patient_id?: string | null;
  payload: Record<string, unknown>;
  target_url: string;
  delivery_status: string;
  http_status?: number | null;
  response_body?: string | null;
  created_at: string;
}

export interface ReminderMessageLog {
  id: string;
  appointment_id: string;
  direction: "outbound" | "inbound";
  channel: "sms" | "whatsapp";
  sender_or_recipient: string;
  message_body: string;
  parsed_intent?: string | null;
  created_at: string;
}

export interface Appointment {
  id: string;
  patient_id?: string | null;
  patient_name: string;
  patient_phone: string;
  patient_email?: string | null;
  department: string;
  clinician_id?: string | null;
  clinician_name: string;
  visit_type: string;
  scheduled_start: string;
  scheduled_end: string;
  status: string;
  reminder_channel: "sms" | "whatsapp";
  reminder_sent_at?: string | null;
  confirmation_code: string;
  notes?: string | null;
  messages: ReminderMessageLog[];
  created_at: string;
  updated_at: string;
}

export interface WaitlistEntry {
  id: string;
  patient_id?: string | null;
  patient_name: string;
  patient_phone: string;
  patient_email?: string | null;
  department: string;
  preferred_clinician?: string | null;
  preferred_window: string;
  urgency_score: number;
  status: string;
  matched_appointment_id?: string | null;
  created_at: string;
}

export interface StaffMember {
  id: string;
  full_name: string;
  staff_role: "physician" | "nurse";
  department: string;
  certifications: string[];
  max_weekly_hours: number;
  hourly_rate: number;
  is_active: boolean;
  assigned_weekly_hours: number;
}

export interface VolumeForecast {
  id: string;
  department: string;
  forecast_date: string;
  shift_window: "morning" | "afternoon" | "night";
  predicted_patients: number;
  required_physicians: number;
  required_nurses: number;
  required_certifications: string[];
}

export interface StaffShift {
  id: string;
  staff_member_id: string;
  staff_name: string;
  staff_role: string;
  staff_certifications: string[];
  department: string;
  shift_date: string;
  shift_window: string;
  start_time: string;
  end_time: string;
  hours: number;
  status: string;
  generated_by_rule: boolean;
  notes?: string | null;
}

export interface ShiftSwapRequest {
  id: string;
  shift_id: string;
  requesting_staff_id: string;
  requesting_staff_name: string;
  target_staff_id?: string | null;
  target_staff_name: string;
  department: string;
  shift_date?: string | null;
  shift_window: string;
  reason: string;
  eligibility_check: Record<string, unknown>;
  status: string;
  reviewed_at?: string | null;
  review_notes?: string | null;
  created_at: string;
}

export interface EligibilityVerification {
  id: string;
  patient_id?: string | null;
  appointment_id?: string | null;
  patient_name: string;
  payer_name: string;
  member_id: string;
  service_date: string;
  verification_window: string;
  coverage_active: boolean;
  plan_name: string;
  copay_primary: number;
  copay_specialist: number;
  deductible_total: number;
  deductible_remaining: number;
  out_of_pocket_remaining: number;
  coinsurance_pct: number;
  status: string;
  x12_271_summary: Record<string, unknown>;
  checked_at: string;
}

export interface ICD10CodeItem {
  code: string;
  description: string;
  confidence: number;
}

export interface CPTCodeItem {
  code: string;
  description: string;
  modifiers: string[];
  units: number;
  charge: number;
  confidence: number;
}

export interface ScrubIssue {
  severity: "error" | "warning";
  code: string;
  field: string;
  message: string;
  auto_fix_hint?: string | null;
}

export interface MedicalClaim {
  id: string;
  claim_number: string;
  patient_id?: string | null;
  appointment_id?: string | null;
  patient_name: string;
  payer_name: string;
  member_id: string;
  rendering_provider: string;
  clinical_notes: string;
  icd10_codes: ICD10CodeItem[];
  cpt_codes: CPTCodeItem[];
  total_charge: number;
  scrub_score: number;
  scrub_issues: ScrubIssue[];
  status: string;
  ai_coding_rationale: string;
  submitted_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ClinicalNote {
  id: string;
  note_number: string;
  patient_id?: string | null;
  appointment_id?: string | null;
  patient_name: string;
  patient_email?: string | null;
  department: string;
  encounter_type: string;
  clinician_name: string;
  raw_transcript: string;
  vitals: Record<string, string>;
  soap_subjective: string;
  soap_objective: string;
  soap_assessment: string;
  soap_plan: string;
  discharge_summary: Record<string, string>;
  status: string;
  signed_by_name?: string | null;
  signed_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface LabResult {
  id: string;
  accession_number: string;
  patient_id?: string | null;
  patient_name: string;
  patient_email?: string | null;
  ordering_provider: string;
  test_panel: string;
  test_name: string;
  value: number;
  unit: string;
  reference_low: number;
  reference_high: number;
  severity: "normal" | "abnormal" | "critical";
  routing_destination: "patient_portal" | "physician_alert_queue";
  plain_language_summary: string;
  portal_released: boolean;
  portal_released_at?: string | null;
  critical_acknowledged: boolean;
  acknowledged_by_name?: string | null;
  acknowledged_at?: string | null;
  clinical_action_note?: string | null;
  collected_at: string;
  created_at: string;
}

export interface InventoryItem {
  id: string;
  sku: string;
  barcode_rfid: string;
  name: string;
  category: string;
  location: string;
  unit: string;
  quantity_on_hand: number;
  par_level: number;
  target_max_level: number;
  unit_cost: number;
  preferred_vendor: string;
  last_scanned_at?: string | null;
  updated_at: string;
}

export interface PurchaseOrder {
  id: string;
  po_number: string;
  inventory_item_id: string;
  sku: string;
  item_name: string;
  vendor_name: string;
  order_quantity: number;
  estimated_cost: number;
  trigger_source: string;
  status: string;
  created_at: string;
  received_at?: string | null;
}

export interface HospitalBed {
  id: string;
  bed_code: string;
  ward: string;
  bed_type: string;
  status: "occupied" | "cleaning_pending" | "cleaning_in_progress" | "available";
  current_patient_name?: string | null;
  current_patient_mrn?: string | null;
  admitted_at?: string | null;
  last_discharged_at?: string | null;
  updated_at: string;
}

export interface HousekeepingTask {
  id: string;
  task_number: string;
  bed_id: string;
  bed_code: string;
  ward: string;
  discharged_patient_name?: string | null;
  triggered_by_name: string;
  assigned_team: string;
  priority: string;
  status: string;
  notes?: string | null;
  triggered_at: string;
  completed_at?: string | null;
}

export interface UtilityComplianceLog {
  id: string;
  log_number: string;
  category: "vaccine_cold_chain" | "medical_gas" | "wastewater_effluent";
  sensor_id: string;
  location: string;
  parameter_name: string;
  measured_value: number;
  unit: string;
  safe_min: number;
  safe_max: number;
  status: "compliant" | "excursion";
  recorded_by_mode: string;
  corrective_action?: string | null;
  recorded_at: string;
}

export interface DashboardAlert {
  id: string;
  severity: "critical" | "warning" | "info";
  module: string;
  title: string;
  href: string;
}

export interface LiveDashboardSnapshot {
  generated_at: string;
  viewer: {
    full_name: string;
    role: string;
    display_name: string;
    authority_level: number;
  };
  alerts: DashboardAlert[];
  modules: {
    intake: Record<string, unknown> & { authorized: boolean; required_permission?: string };
    scheduling: Record<string, unknown> & { authorized: boolean; required_permission?: string };
    billing: Record<string, unknown> & { authorized: boolean; required_permission?: string };
    clinical: Record<string, unknown> & { authorized: boolean; required_permission?: string };
    operations: Record<string, unknown> & { authorized: boolean; required_permission?: string };
  };
  n8n_telemetry: {
    authorized: boolean;
    required_permission?: string;
    total_events?: number;
    dispatched_or_callback?: number;
    recent_events?: {
      id: string;
      module: string;
      event_type: string;
      delivery_status: string;
      created_at: string;
    }[];
  };
}

export interface PriorAuthorization {
  id: string;
  auth_reference: string;
  patient_id?: string | null;
  appointment_id?: string | null;
  patient_name: string;
  payer_name: string;
  member_id: string;
  procedure_name: string;
  cpt_code: string;
  icd10_code: string;
  ordering_provider: string;
  clinical_justification: string;
  portal_name: string;
  status: string;
  payer_auth_number?: string | null;
  poll_count: number;
  last_polled_at?: string | null;
  status_history: { timestamp: string; status: string; note: string }[];
  submitted_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ClinicalNote {
  id: string;
  note_number: string;
  patient_id?: string | null;
  appointment_id?: string | null;
  patient_name: string;
  patient_email?: string | null;
  department: string;
  encounter_type: string;
  clinician_name: string;
  raw_transcript: string;
  vitals: Record<string, string>;
  soap_subjective: string;
  soap_objective: string;
  soap_assessment: string;
  soap_plan: string;
  discharge_summary: Record<string, string>;
  status: string;
  signed_by_name?: string | null;
  signed_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface LabResult {
  id: string;
  accession_number: string;
  patient_id?: string | null;
  patient_name: string;
  patient_email?: string | null;
  ordering_provider: string;
  test_panel: string;
  test_name: string;
  value: number;
  unit: string;
  reference_low: number;
  reference_high: number;
  severity: "normal" | "abnormal" | "critical";
  routing_destination: "patient_portal" | "physician_alert_queue";
  plain_language_summary: string;
  portal_released: boolean;
  portal_released_at?: string | null;
  critical_acknowledged: boolean;
  acknowledged_by_name?: string | null;
  acknowledged_at?: string | null;
  clinical_action_note?: string | null;
  collected_at: string;
  created_at: string;
}

export interface InventoryItem {
  id: string;
  sku: string;
  barcode_rfid: string;
  name: string;
  category: string;
  location: string;
  unit: string;
  quantity_on_hand: number;
  par_level: number;
  target_max_level: number;
  unit_cost: number;
  preferred_vendor: string;
  last_scanned_at?: string | null;
  updated_at: string;
}

export interface PurchaseOrder {
  id: string;
  po_number: string;
  inventory_item_id: string;
  sku: string;
  item_name: string;
  vendor_name: string;
  order_quantity: number;
  estimated_cost: number;
  trigger_source: string;
  status: string;
  created_at: string;
  received_at?: string | null;
}

export interface HospitalBed {
  id: string;
  bed_code: string;
  ward: string;
  bed_type: string;
  status: "occupied" | "cleaning_pending" | "cleaning_in_progress" | "available";
  current_patient_name?: string | null;
  current_patient_mrn?: string | null;
  admitted_at?: string | null;
  last_discharged_at?: string | null;
  updated_at: string;
}

export interface HousekeepingTask {
  id: string;
  task_number: string;
  bed_id: string;
  bed_code: string;
  ward: string;
  discharged_patient_name?: string | null;
  triggered_by_name: string;
  assigned_team: string;
  priority: string;
  status: string;
  notes?: string | null;
  triggered_at: string;
  completed_at?: string | null;
}

export interface UtilityComplianceLog {
  id: string;
  log_number: string;
  category: "vaccine_cold_chain" | "medical_gas" | "wastewater_effluent";
  sensor_id: string;
  location: string;
  parameter_name: string;
  measured_value: number;
  unit: string;
  safe_min: number;
  safe_max: number;
  status: "compliant" | "excursion";
  recorded_by_mode: string;
  corrective_action?: string | null;
  recorded_at: string;
}

export interface DashboardAlert {
  id: string;
  severity: "critical" | "warning" | "info";
  module: string;
  title: string;
  href: string;
}

export interface LiveDashboardSnapshot {
  generated_at: string;
  viewer: {
    full_name: string;
    role: string;
    display_name: string;
    authority_level: number;
  };
  alerts: DashboardAlert[];
  modules: {
    intake: Record<string, unknown> & { authorized: boolean; required_permission?: string };
    scheduling: Record<string, unknown> & { authorized: boolean; required_permission?: string };
    billing: Record<string, unknown> & { authorized: boolean; required_permission?: string };
    clinical: Record<string, unknown> & { authorized: boolean; required_permission?: string };
    operations: Record<string, unknown> & { authorized: boolean; required_permission?: string };
  };
  n8n_telemetry: {
    authorized: boolean;
    required_permission?: string;
    total_events?: number;
    dispatched_or_callback?: number;
    recent_events?: {
      id: string;
      module: string;
      event_type: string;
      delivery_status: string;
      created_at: string;
    }[];
  };
}
