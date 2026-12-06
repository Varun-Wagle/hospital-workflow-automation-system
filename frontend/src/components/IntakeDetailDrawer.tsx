"use client";

import React, { useState } from "react";
import {
  CheckCircle2,
  Code2,
  FileCheck2,
  HeartPulse,
  Lock,
  ShieldAlert,
  UserCheck,
} from "lucide-react";
import type { IntakeSessionDetail, RolePolicy } from "@/lib/types";

interface IntakeDetailDrawerProps {
  detail: IntakeSessionDetail | null;
  policy: RolePolicy | null;
  onStatusChange: (sessionId: string, status: string) => Promise<void>;
}

function RestrictedNotice({ section, roleName }: { section: string; roleName: string }) {
  return (
    <div className="flex items-center gap-2.5 rounded-xl border border-amber-200 bg-amber-50/80 p-3 text-xs text-amber-900">
      <Lock className="h-4 w-4 shrink-0 text-amber-600" />
      <div>
        <span className="font-semibold">{section} Masked:</span> Current role (
        <span className="font-medium">{roleName}</span>) does not have authority to view this data
        category.
      </div>
    </div>
  );
}

export function IntakeDetailDrawer({
  detail,
  policy,
  onStatusChange,
}: IntakeDetailDrawerProps) {
  const [showFhir, setShowFhir] = useState(false);

  if (!detail) {
    return (
      <div className="flex min-h-[320px] flex-col items-center justify-center rounded-2xl border border-dashed border-slate-200 bg-white p-8 text-center">
        <UserCheck className="mb-2 h-9 w-9 text-slate-300" />
        <p className="text-sm font-medium text-slate-700">Select a patient from the intake queue</p>
        <p className="mt-1 text-xs text-slate-500">
          View role-filtered demographics, medical history, signed consents, OCR scans, and HL7 FHIR
          EHR sync status.
        </p>
      </div>
    );
  }

  const patient = detail.patient;
  const restricted = new Set(detail.restricted_sections);
  const roleLabel = policy?.display_name || "Active Role";

  return (
    <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-lg font-bold text-slate-900">
              {patient ? `${patient.first_name} ${patient.last_name}` : detail.patient_name_hint}
            </h3>
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-mono font-semibold text-slate-700">
              {detail.invite_token}
            </span>
            {patient?.mrn && (
              <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-xs font-mono font-semibold text-teal-800">
                {patient.mrn}
              </span>
            )}
          </div>
          <p className="mt-1 text-xs text-slate-500">
            {detail.department} &middot; {detail.visit_type}
            {detail.assigned_clinician ? ` · ${detail.assigned_clinician}` : ""}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {policy?.can_manage_intake && detail.status !== "verified" && detail.status !== "checked_in" && (
            <button
              type="button"
              onClick={() => void onStatusChange(detail.id, "verified")}
              className="rounded-lg border border-teal-200 bg-teal-50 px-3 py-1.5 text-xs font-semibold text-teal-800 hover:bg-teal-100"
            >
              Mark Verified
            </button>
          )}
          {policy?.can_manage_intake && detail.status !== "checked_in" && (
            <button
              type="button"
              onClick={() => void onStatusChange(detail.id, "checked_in")}
              className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-700"
            >
              <CheckCircle2 className="h-3.5 w-3.5" />
              Complete Check-In
            </button>
          )}
        </div>
      </div>

      {!patient ? (
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs text-slate-600">
          Patient has been invited via token <span className="font-mono font-semibold">{detail.invite_token}</span>{" "}
          but has not submitted digital pre-check-in yet.
        </div>
      ) : (
        <div className="space-y-4">
          {/* Demographics */}
          <section className="space-y-2">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Patient Demographics
            </h4>
            {restricted.has("demographics") ? (
              <RestrictedNotice section="Demographics" roleName={roleLabel} />
            ) : (
              <div className="grid gap-2 rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs sm:grid-cols-3">
                <div>
                  <span className="text-slate-400">DOB:</span>{" "}
                  <span className="font-medium text-slate-800">{patient.date_of_birth || "—"}</span>
                </div>
                <div>
                  <span className="text-slate-400">Phone:</span>{" "}
                  <span className="font-medium text-slate-800">{patient.phone}</span>
                </div>
                <div>
                  <span className="text-slate-400">Email:</span>{" "}
                  <span className="font-medium text-slate-800">{patient.email || "—"}</span>
                </div>
                <div className="sm:col-span-2">
                  <span className="text-slate-400">Address:</span>{" "}
                  <span className="font-medium text-slate-800">
                    {[patient.address_line1, patient.city, patient.state, patient.postal_code]
                      .filter(Boolean)
                      .join(", ") || "—"}
                  </span>
                </div>
                <div>
                  <span className="text-slate-400">EHR Sync:</span>{" "}
                  <span className="font-semibold text-emerald-700">
                    {patient.ehr_sync_status.toUpperCase()} ({patient.ehr_external_id})
                  </span>
                </div>
              </div>
            )}
          </section>

          {/* Medical History */}
          <section className="space-y-2">
            <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
              <HeartPulse className="h-3.5 w-3.5 text-rose-500" />
              Clinical Medical History
            </h4>
            {restricted.has("medical_history") ? (
              <RestrictedNotice section="Medical History & Clinical Notes" roleName={roleLabel} />
            ) : patient.medical_history ? (
              <div className="space-y-2 rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs">
                <div>
                  <span className="font-semibold text-slate-700">Reason for Visit:</span>{" "}
                  <span className="text-slate-800">
                    {patient.medical_history.reason_for_visit || "Not specified"} (Pain:{" "}
                    {patient.medical_history.pain_level}/10)
                  </span>
                </div>
                <div className="flex flex-wrap gap-2">
                  <span className="font-semibold text-slate-700">Allergies:</span>
                  {patient.medical_history.allergies.length === 0 ? (
                    <span className="text-slate-500">NKDA</span>
                  ) : (
                    patient.medical_history.allergies.map((a, i) => (
                      <span
                        key={i}
                        className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2 py-0.5 text-[11px] font-medium text-rose-800"
                      >
                        <ShieldAlert className="h-3 w-3" />
                        {a.substance} ({a.severity})
                      </span>
                    ))
                  )}
                </div>
                <div>
                  <span className="font-semibold text-slate-700">Medications:</span>{" "}
                  {patient.medical_history.medications.length === 0
                    ? "None reported"
                    : patient.medical_history.medications
                        .map((m) => `${m.name} ${m.dosage} ${m.frequency}`.trim())
                        .join(" · ")}
                </div>
                <div>
                  <span className="font-semibold text-slate-700">Conditions:</span>{" "}
                  {patient.medical_history.chronic_conditions.join(", ") || "None"}
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-500">No medical history recorded yet.</p>
            )}
          </section>

          {/* Insurance */}
          <section className="space-y-2">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Insurance Coverage
            </h4>
            {restricted.has("insurance_policies") ? (
              <RestrictedNotice section="Insurance Coverage" roleName={roleLabel} />
            ) : patient.insurance_policies.length === 0 ? (
              <p className="text-xs text-slate-500">No insurance policy on file yet.</p>
            ) : (
              <div className="grid gap-2 sm:grid-cols-2">
                {patient.insurance_policies.map((ins) => (
                  <div
                    key={ins.id}
                    className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-slate-900">{ins.payer_name}</span>
                      <span className="rounded-full bg-blue-100 px-2 py-0.5 text-[10px] font-semibold text-blue-800">
                        {ins.verification_status}
                      </span>
                    </div>
                    <div className="mt-1 text-slate-600">
                      Member ID: <span className="font-mono font-medium">{ins.member_id}</span>
                      {ins.group_number ? ` · Group: ${ins.group_number}` : ""}
                    </div>
                    {(ins.copay_primary || ins.plan_type) && (
                      <div className="mt-0.5 text-slate-500">
                        {ins.plan_type || "Plan"} {ins.copay_primary ? `· PCP ${ins.copay_primary}` : ""}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Digital Consents */}
          <section className="space-y-2">
            <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
              <FileCheck2 className="h-3.5 w-3.5 text-teal-600" />
              Signed Digital Consents
            </h4>
            {restricted.has("consent_records") ? (
              <RestrictedNotice section="Consent Signatures" roleName={roleLabel} />
            ) : patient.consent_records.length === 0 ? (
              <p className="text-xs text-slate-500">No signed consents yet.</p>
            ) : (
              <div className="grid gap-2 sm:grid-cols-2">
                {patient.consent_records.map((c) => (
                  <div
                    key={c.id}
                    className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 p-2.5 text-xs"
                  >
                    <div>
                      <div className="font-semibold text-slate-800">
                        {c.consent_type.replaceAll("_", " ").toUpperCase()}
                      </div>
                      <div className="text-[11px] text-slate-500">
                        Signed by {c.signer_name} &middot;{" "}
                        {new Date(c.signed_at).toLocaleString()}
                      </div>
                    </div>
                    <img
                      src={c.signature_data_url}
                      alt="Consent signature"
                      className="h-10 w-24 rounded border border-slate-200 bg-white object-contain"
                    />
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* FHIR EHR Bundle Preview */}
          <section className="space-y-2">
            <div className="flex items-center justify-between">
              <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
                <Code2 className="h-3.5 w-3.5 text-indigo-600" />
                HL7 FHIR R4 EHR Sync Payload
              </h4>
              {!restricted.has("ehr_fhir_bundle") && patient.ehr_fhir_bundle && (
                <button
                  type="button"
                  onClick={() => setShowFhir((v) => !v)}
                  className="text-xs font-medium text-indigo-600 hover:underline"
                >
                  {showFhir ? "Hide FHIR Bundle" : "Inspect FHIR R4 JSON"}
                </button>
              )}
            </div>
            {restricted.has("ehr_fhir_bundle") ? (
              <RestrictedNotice section="EHR Audit & FHIR Payload" roleName={roleLabel} />
            ) : (
              showFhir &&
              patient.ehr_fhir_bundle && (
                <pre className="max-h-56 overflow-auto rounded-xl bg-slate-900 p-3 text-[11px] text-emerald-200">
                  {JSON.stringify(patient.ehr_fhir_bundle, null, 2)}
                </pre>
              )
            )}
          </section>
        </div>
      )}
    </div>
  );
}
