"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Lock, ShieldCheck } from "lucide-react";
import { useAuth } from "@/components/AuthProvider";
import { api } from "@/lib/api";
import type { RolePolicy } from "@/lib/types";

const PERMISSION_COLUMNS: { key: keyof RolePolicy; label: string }[] = [
  { key: "can_view_demographics", label: "Demographics" },
  { key: "can_view_medical_history", label: "Medical History" },
  { key: "can_view_insurance", label: "Insurance" },
  { key: "can_view_consent_signatures", label: "Consents" },
  { key: "can_view_ocr_raw", label: "OCR Scans" },
  { key: "can_view_audit_logs", label: "EHR / n8n Audit" },
  { key: "can_manage_intake", label: "Manage Queue" },
  { key: "can_verify_ocr", label: "Verify OCR" },
  { key: "can_manage_appointments", label: "Appointments" },
  { key: "can_manage_roster", label: "Shift Roster" },
  { key: "can_approve_shift_swaps", label: "Approve Swaps" },
  { key: "can_verify_eligibility", label: "Eligibility" },
  { key: "can_manage_claims", label: "Claims Scrub" },
  { key: "can_manage_prior_auth", label: "Prior Auth" },
  { key: "can_view_clinical_notes", label: "Clinical Notes" },
  { key: "can_sign_clinical_notes", label: "Sign SOAP" },
  { key: "can_manage_lab_routing", label: "Lab Routing" },
  { key: "can_manage_inventory", label: "Inventory" },
  { key: "can_manage_bed_discharge", label: "Bed Discharge" },
  { key: "can_manage_facility_compliance", label: "Compliance" },
];

export default function AuthorityMatrixPage() {
  const { policy: activePolicy, user, refreshAuth } = useAuth();
  const [policies, setPolicies] = useState<RolePolicy[]>([]);
  const [saving, setSaving] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadPolicies = useCallback(async () => {
    try {
      const data = await api.listPolicies();
      setPolicies(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load policies");
    }
  }, []);

  useEffect(() => {
    if (user) {
      void loadPolicies();
    }
  }, [user, loadPolicies]);

  const togglePermission = async (role: string, key: keyof RolePolicy, currentVal: boolean) => {
    if (!activePolicy?.can_manage_policies) return;
    setSaving(`${role}:${key}`);
    setError(null);
    try {
      const updated = await api.updatePolicy(role, { [key]: !currentVal });
      setPolicies((prev) => prev.map((p) => (p.role === role ? updated : p)));
      if (role === activePolicy.role) {
        await refreshAuth();
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update policy");
    } finally {
      setSaving(null);
    }
  };

  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="flex items-center gap-2 text-lg font-bold text-slate-900">
              <ShieldCheck className="h-5 w-5 text-amber-600" />
              Role-Based Data Authority &amp; Visibility Matrix
            </h1>
            <p className="mt-1 text-xs text-slate-500">
              Configure exactly which hospital roles can see patient demographics, clinical history,
              insurance coverage, consent signatures, OCR extractions, and n8n audit logs.
            </p>
          </div>
          {!activePolicy?.can_manage_policies && (
            <div className="inline-flex items-center gap-1.5 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
              <Lock className="h-3.5 w-3.5" />
              Switch to <strong>Facility Ops Admin</strong> or <strong>CMIO / Super Admin</strong>{" "}
              to edit authority toggles.
            </div>
          )}
        </div>

        {error && (
          <div className="mt-3 rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
            {error}
          </div>
        )}

        <div className="mt-5 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[11px] uppercase text-slate-600">
              <tr>
                <th className="px-3 py-2.5">Role &amp; Authority Tier</th>
                {PERMISSION_COLUMNS.map((col) => (
                  <th key={col.key} className="px-2 py-2.5 text-center">
                    {col.label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {policies.map((p) => (
                <tr key={p.role} className={p.role === activePolicy?.role ? "bg-teal-50/40" : ""}>
                  <td className="px-3 py-3">
                    <div className="flex items-center gap-2">
                      <span className="rounded bg-slate-900 px-1.5 py-0.5 font-mono text-[10px] font-bold text-white">
                        L{p.authority_level}
                      </span>
                      <span className="font-semibold text-slate-900">{p.display_name}</span>
                    </div>
                    <div className="mt-0.5 text-[11px] text-slate-500">{p.description}</div>
                  </td>
                  {PERMISSION_COLUMNS.map((col) => {
                    const checked = Boolean(p[col.key]);
                    const disabled =
                      !activePolicy?.can_manage_policies || saving === `${p.role}:${col.key}`;
                    return (
                      <td key={col.key} className="px-2 py-3 text-center">
                        <input
                          type="checkbox"
                          checked={checked}
                          disabled={disabled}
                          onChange={() => void togglePermission(p.role, col.key, checked)}
                          className="h-4 w-4 accent-teal-600 cursor-pointer disabled:cursor-not-allowed disabled:opacity-60"
                        />
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
