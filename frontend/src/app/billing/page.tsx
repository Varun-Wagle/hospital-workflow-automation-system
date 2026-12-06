"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  CreditCard,
  FileCheck,
  FileSearch,
  Lock,
  RefreshCw,
  Send,
  ShieldAlert,
  Sparkles,
  Wand2,
  Workflow,
} from "lucide-react";
import { useAuth } from "@/components/AuthProvider";
import { api } from "@/lib/api";
import type {
  CPTCodeItem,
  EligibilityVerification,
  ICD10CodeItem,
  MedicalClaim,
  PriorAuthorization,
  WorkflowEvent,
} from "@/lib/types";

export default function BillingPage() {
  const { user, policy } = useAuth();
  const [activeTab, setActiveTab] = useState<"eligibility" | "claims" | "prior_auth" | "events">(
    "eligibility"
  );
  const [loading, setLoading] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Data state
  const [eligibilities, setEligibilities] = useState<EligibilityVerification[]>([]);
  const [claims, setClaims] = useState<MedicalClaim[]>([]);
  const [priorAuths, setPriorAuths] = useState<PriorAuthorization[]>([]);
  const [events, setEvents] = useState<WorkflowEvent[]>([]);

  // Eligibility form
  const [eligName, setEligName] = useState("Aria Montgomery");
  const [eligPayer, setEligPayer] = useState("BlueCross BlueShield of Texas");
  const [eligMemberId, setEligMemberId] = useState("BCB778899");

  // Claim + AI coding form
  const [claimName, setClaimName] = useState("Aria Montgomery");
  const [claimPayer, setClaimPayer] = useState("BlueCross PPO");
  const [claimMemberId, setClaimMemberId] = useState("BCB778899");
  const [claimNotes, setClaimNotes] = useState(
    "Telehealth follow-up for essential hypertension and right knee pain; discussed conservative physical therapy and ordered right knee MRI without contrast."
  );
  const [previewIcd, setPreviewIcd] = useState<ICD10CodeItem[]>([]);
  const [previewCpt, setPreviewCpt] = useState<CPTCodeItem[]>([]);
  const [previewRationale, setPreviewRationale] = useState<string>("");

  // Prior Auth form
  const [paName, setPaName] = useState("Aria Montgomery");
  const [paPayer, setPaPayer] = useState("BlueCross PPO");
  const [paMemberId, setPaMemberId] = useState("BCB778899");
  const [paProcedure, setPaProcedure] = useState("MRI Right Knee Without Contrast");
  const [paCpt, setPaCpt] = useState("73721");
  const [paIcd, setPaIcd] = useState("M25.561");
  const [paJustification, setPaJustification] = useState(
    "Persistent medial knee pain and locking unresponsive to 6 weeks of physical therapy."
  );

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      if (policy?.can_verify_eligibility || policy?.can_manage_claims) {
        setEligibilities(await api.listEligibility());
      } else {
        setEligibilities([]);
      }

      if (policy?.can_manage_claims) {
        setClaims(await api.listClaims());
      } else {
        setClaims([]);
      }

      if (policy?.can_manage_prior_auth || policy?.can_manage_claims) {
        setPriorAuths(await api.listPriorAuths());
      } else {
        setPriorAuths([]);
      }

      if (
        policy?.can_view_audit_logs ||
        policy?.can_manage_claims ||
        policy?.can_verify_eligibility ||
        policy?.can_manage_prior_auth
      ) {
        setEvents(await api.listBillingEvents(25));
      } else {
        setEvents([]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load billing records");
    } finally {
      setLoading(false);
    }
  }, [policy]);

  useEffect(() => {
    if (user) {
      void loadAll();
    }
  }, [user, loadAll]);

  const handleVerifySingle = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const res = await api.verifyEligibility({
        patient_name: eligName,
        payer_name: eligPayer,
        member_id: eligMemberId,
        verification_window: "manual_desk",
      });
      setBanner(
        `X12 271 check for ${res.patient_name}: ${
          res.coverage_active ? "ACTIVE COVERAGE" : "INACTIVE COVERAGE"
        } (PCP $${res.copay_primary}, Deductible rem $${res.deductible_remaining})`
      );
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Eligibility check failed");
    }
  };

  const handle48hSweep = async () => {
    setError(null);
    try {
      const swept = await api.sweep48hEligibility();
      setBanner(`48-hour pre-visit sweep completed: verified ${swept.length} upcoming appointment(s).`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "48h sweep failed");
    }
  };

  const handlePreviewCoding = async () => {
    setError(null);
    try {
      const suggested = await api.suggestCodes({ clinical_notes: claimNotes });
      setPreviewIcd(suggested.icd10_codes);
      setPreviewCpt(suggested.cpt_codes);
      setPreviewRationale(suggested.rationale);
    } catch (err) {
      setError(err instanceof Error ? err.message : "AI coding suggestion failed");
    }
  };

  const handleCreateClaim = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const created = await api.createClaim({
        patient_name: claimName,
        payer_name: claimPayer,
        member_id: claimMemberId,
        clinical_notes: claimNotes,
        auto_code_from_notes: previewIcd.length === 0 && previewCpt.length === 0,
        icd10_codes: previewIcd,
        cpt_codes: previewCpt,
      });
      setPreviewIcd([]);
      setPreviewCpt([]);
      setPreviewRationale("");
      setBanner(
        `Claim ${created.claim_number} created & scrubbed (Score ${created.scrub_score}/100, Status: ${created.status}).`
      );
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create claim");
    }
  };

  const handleAutoFixClaim = async (claimId: string) => {
    setError(null);
    try {
      const fixed = await api.autoFixClaim(claimId);
      setBanner(`Auto-fixed modifiers on ${fixed.claim_number}; new scrub score ${fixed.scrub_score}/100.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Auto-fix failed");
    }
  };

  const handleSubmitClaim = async (claimId: string) => {
    setError(null);
    try {
      const submitted = await api.submitClaim(claimId);
      setBanner(`Submitted clean claim ${submitted.claim_number} ($${submitted.total_charge.toFixed(2)}).`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Claim submission blocked by scrubber");
    }
  };

  const handleCreatePriorAuth = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const created = await api.createPriorAuth({
        patient_name: paName,
        payer_name: paPayer,
        member_id: paMemberId,
        procedure_name: paProcedure,
        cpt_code: paCpt,
        icd10_code: paIcd,
        clinical_justification: paJustification,
      });
      setBanner(`Prior Authorization ${created.auth_reference} submitted to ${created.portal_name}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Prior Auth submission failed");
    }
  };

  const handlePollPriorAuth = async (paId: string) => {
    setError(null);
    try {
      const polled = await api.pollPriorAuth(paId);
      setBanner(
        `Polled ${polled.auth_reference}: Status is now ${polled.status.toUpperCase()}` +
          (polled.payer_auth_number ? ` (${polled.payer_auth_number})` : "")
      );
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Polling failed");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900">
            Module 3: Revenue Cycle &amp; Insurance Billing
          </h1>
          <p className="text-xs text-slate-500">
            48h real-time eligibility verification, AI ICD-10/CPT coding &amp; claims scrubbing, and
            automated prior authorization portal polling.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void loadAll()}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {[
          { id: "eligibility", label: "Real-Time Eligibility (48h)", icon: FileCheck },
          { id: "claims", label: "AI Coding & Claims Scrubber", icon: Sparkles },
          { id: "prior_auth", label: "Prior Authorization Tracker", icon: FileSearch },
          { id: "events", label: `n8n Billing Stream (${events.length})`, icon: Workflow },
        ].map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id as typeof activeTab)}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                activeTab === tab.id
                  ? "bg-indigo-600 text-white"
                  : "bg-white text-slate-600 border border-slate-200 hover:bg-slate-50"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {banner && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs text-emerald-900">
          <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
          <span>{banner}</span>
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-700">
          {error}
        </div>
      )}

      {/* TAB 1: ELIGIBILITY */}
      {activeTab === "eligibility" && (
        <div className="space-y-5">
          {!policy?.can_verify_eligibility && !policy?.can_manage_claims ? (
            <div className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
              <Lock className="h-4 w-4 shrink-0" />
              Active role lacks `can_verify_eligibility` authority. Switch to Billing Specialist,
              Front Desk, Physician, or Super Admin.
            </div>
          ) : (
            <div className="grid gap-6 lg:grid-cols-12">
              <div className="lg:col-span-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-sm font-bold text-slate-900">Instant X12 270/271 Check</h2>
                </div>
                <form onSubmit={handleVerifySingle} className="space-y-3 text-xs">
                  <div>
                    <label className="mb-1 block text-slate-600 font-medium">Patient Name</label>
                    <input
                      required
                      value={eligName}
                      onChange={(e) => setEligName(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 px-3 py-1.5"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-slate-600 font-medium">Insurance Payer</label>
                    <input
                      required
                      value={eligPayer}
                      onChange={(e) => setEligPayer(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 px-3 py-1.5"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-slate-600 font-medium">
                      Member ID (end in 999 to simulate inactive)
                    </label>
                    <input
                      required
                      value={eligMemberId}
                      onChange={(e) => setEligMemberId(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 px-3 py-1.5 font-mono uppercase"
                    />
                  </div>
                  <button
                    type="submit"
                    disabled={!policy?.can_verify_eligibility}
                    className="w-full rounded-lg bg-indigo-600 py-2 font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
                  >
                    Run Real-Time Eligibility Check
                  </button>
                </form>

                <div className="border-t border-slate-100 pt-3">
                  <button
                    type="button"
                    disabled={!policy?.can_verify_eligibility}
                    onClick={() => void handle48hSweep()}
                    className="w-full rounded-lg border border-indigo-200 bg-indigo-50 py-2 text-xs font-semibold text-indigo-800 hover:bg-indigo-100 disabled:opacity-50"
                  >
                    Run Automated 48h Pre-Visit Sweep
                  </button>
                </div>
              </div>

              <div className="lg:col-span-8 space-y-3">
                <h2 className="text-sm font-bold text-slate-900">
                  Verified Benefit Responses ({eligibilities.length})
                </h2>
                {eligibilities.map((el) => (
                  <div
                    key={el.id}
                    className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs text-xs space-y-2"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <span className="text-sm font-bold text-slate-900">{el.patient_name}</span>{" "}
                        <span className="font-mono text-slate-500">({el.member_id})</span>
                        <div className="text-[11px] text-slate-500">
                          {el.plan_name} &middot; Window: {el.verification_window}
                        </div>
                      </div>
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                          el.coverage_active
                            ? "bg-emerald-100 text-emerald-800"
                            : "bg-rose-100 text-rose-800"
                        }`}
                      >
                        {el.coverage_active ? "ACTIVE COVERAGE" : "INACTIVE / TERMINATED"}
                      </span>
                    </div>

                    <div className="grid gap-2 rounded-xl bg-slate-50 p-3 sm:grid-cols-4">
                      <div>
                        <div className="text-slate-400">PCP Copay</div>
                        <div className="font-bold text-slate-900">${el.copay_primary}</div>
                      </div>
                      <div>
                        <div className="text-slate-400">Specialist Copay</div>
                        <div className="font-bold text-slate-900">${el.copay_specialist}</div>
                      </div>
                      <div>
                        <div className="text-slate-400">Deductible Remaining</div>
                        <div className="font-bold text-slate-900">
                          ${el.deductible_remaining} / ${el.deductible_total}
                        </div>
                      </div>
                      <div>
                        <div className="text-slate-400">Coinsurance</div>
                        <div className="font-bold text-slate-900">{el.coinsurance_pct}%</div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 2: AI CODING & CLAIMS SCRUBBER */}
      {activeTab === "claims" && (
        <div className="space-y-5">
          {!policy?.can_manage_claims ? (
            <div className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
              <Lock className="h-4 w-4 shrink-0" />
              Active role lacks `can_manage_claims` authority. Switch to Billing Specialist,
              Facility Ops Admin, or Super Admin to scrub and submit claims.
            </div>
          ) : (
            <div className="grid gap-6 lg:grid-cols-12">
              <div className="lg:col-span-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-3">
                <h2 className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
                  <Sparkles className="h-4 w-4 text-indigo-600" />
                  AI Coding &amp; Claim Builder
                </h2>
                <form onSubmit={handleCreateClaim} className="space-y-3 text-xs">
                  <div className="grid grid-cols-2 gap-2">
                    <input
                      required
                      placeholder="Patient Name"
                      value={claimName}
                      onChange={(e) => setClaimName(e.target.value)}
                      className="rounded-lg border border-slate-300 px-2.5 py-1.5"
                    />
                    <input
                      required
                      placeholder="Member ID"
                      value={claimMemberId}
                      onChange={(e) => setClaimMemberId(e.target.value)}
                      className="rounded-lg border border-slate-300 px-2.5 py-1.5 font-mono uppercase"
                    />
                  </div>
                  <input
                    required
                    placeholder="Insurance Payer"
                    value={claimPayer}
                    onChange={(e) => setClaimPayer(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
                  />
                  <div>
                    <label className="mb-1 block font-medium text-slate-600">
                      Clinical Encounter Notes
                    </label>
                    <textarea
                      rows={4}
                      required
                      value={claimNotes}
                      onChange={(e) => setClaimNotes(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 p-2.5"
                    />
                  </div>

                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => void handlePreviewCoding()}
                      className="flex-1 rounded-lg border border-indigo-200 bg-indigo-50 py-2 font-semibold text-indigo-800 hover:bg-indigo-100"
                    >
                      Suggest ICD-10 / CPT
                    </button>
                    <button
                      type="submit"
                      className="flex-1 rounded-lg bg-indigo-600 py-2 font-semibold text-white hover:bg-indigo-700"
                    >
                      Create &amp; Scrub Claim
                    </button>
                  </div>
                </form>

                {(previewIcd.length > 0 || previewCpt.length > 0) && (
                  <div className="space-y-2 rounded-xl border border-indigo-200 bg-indigo-50/40 p-3 text-xs">
                    <div className="font-bold text-indigo-900">AI Suggested Codes</div>
                    <div className="flex flex-wrap gap-1">
                      {previewIcd.map((i) => (
                        <span
                          key={i.code}
                          className="rounded bg-white px-2 py-0.5 font-mono text-[11px] font-semibold text-slate-800 border border-slate-200"
                        >
                          {i.code} ({Math.round(i.confidence * 100)}%)
                        </span>
                      ))}
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {previewCpt.map((c) => (
                        <span
                          key={c.code}
                          className="rounded bg-indigo-100 px-2 py-0.5 font-mono text-[11px] font-semibold text-indigo-900"
                        >
                          {c.code}
                          {c.modifiers.length ? `-${c.modifiers.join("-")}` : ""} (${c.charge})
                        </span>
                      ))}
                    </div>
                    <p className="text-[11px] text-slate-600">{previewRationale}</p>
                  </div>
                )}
              </div>

              <div className="lg:col-span-7 space-y-3">
                <h2 className="text-sm font-bold text-slate-900">
                  Claims Scrubbing Workbench ({claims.length})
                </h2>
                {claims.map((clm) => (
                  <div
                    key={clm.id}
                    className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs text-xs space-y-3"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-sm font-bold text-slate-900">
                            {clm.claim_number}
                          </span>
                          <span className="font-semibold text-slate-700">{clm.patient_name}</span>
                          <span className="font-mono text-slate-500">({clm.member_id})</span>
                        </div>
                        <div className="text-[11px] text-slate-500">
                          {clm.payer_name} &middot; {clm.rendering_provider} &middot; Total:{" "}
                          <strong>${clm.total_charge.toFixed(2)}</strong>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <span
                          className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                            clm.scrub_score >= 90
                              ? "bg-emerald-100 text-emerald-800"
                              : "bg-amber-100 text-amber-800"
                          }`}
                        >
                          Scrub {clm.scrub_score}/100
                        </span>
                        <span
                          className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                            clm.status === "submitted"
                              ? "bg-emerald-600 text-white"
                              : clm.status === "ready_to_submit"
                              ? "bg-teal-100 text-teal-800"
                              : "bg-rose-100 text-rose-800"
                          }`}
                        >
                          {clm.status.replaceAll("_", " ")}
                        </span>
                      </div>
                    </div>

                    <div className="flex flex-wrap gap-1.5">
                      {clm.icd10_codes.map((icd, idx) => (
                        <span
                          key={idx}
                          className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-800"
                        >
                          ICD: {icd.code}
                        </span>
                      ))}
                      {clm.cpt_codes.map((cpt, idx) => (
                        <span
                          key={idx}
                          className="rounded bg-indigo-50 px-2 py-0.5 font-mono text-[11px] font-semibold text-indigo-800"
                        >
                          CPT: {cpt.code}
                          {cpt.modifiers.length ? `-${cpt.modifiers.join("-")}` : ""} ($
                          {cpt.charge})
                        </span>
                      ))}
                    </div>

                    {clm.scrub_issues.length > 0 && (
                      <div className="space-y-1.5 rounded-xl border border-amber-200 bg-amber-50/70 p-3">
                        {clm.scrub_issues.map((iss, idx) => (
                          <div key={idx} className="flex items-start gap-2 text-[11px]">
                            {iss.severity === "error" ? (
                              <ShieldAlert className="h-3.5 w-3.5 shrink-0 text-rose-600 mt-0.5" />
                            ) : (
                              <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-amber-600 mt-0.5" />
                            )}
                            <div>
                              <span className="font-semibold text-slate-900">[{iss.code}]</span>{" "}
                              <span className="text-slate-700">{iss.message}</span>
                              {iss.auto_fix_hint && (
                                <div className="text-slate-500">Hint: {iss.auto_fix_hint}</div>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}

                    {clm.status !== "submitted" && (
                      <div className="flex justify-end gap-2">
                        {clm.scrub_issues.length > 0 && (
                          <button
                            type="button"
                            onClick={() => void handleAutoFixClaim(clm.id)}
                            className="inline-flex items-center gap-1 rounded-lg border border-amber-300 bg-amber-50 px-3 py-1.5 font-semibold text-amber-900 hover:bg-amber-100"
                          >
                            <Wand2 className="h-3.5 w-3.5" /> Auto-Fix Modifiers
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => void handleSubmitClaim(clm.id)}
                          className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3.5 py-1.5 font-semibold text-white hover:bg-emerald-700"
                        >
                          <Send className="h-3.5 w-3.5" /> Submit Claim
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 3: PRIOR AUTHORIZATION */}
      {activeTab === "prior_auth" && (
        <div className="space-y-5">
          {!policy?.can_manage_prior_auth && !policy?.can_manage_claims ? (
            <div className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
              <Lock className="h-4 w-4 shrink-0" />
              Active role lacks `can_manage_prior_auth` authority.
            </div>
          ) : (
            <div className="grid gap-6 lg:grid-cols-12">
              <div className="lg:col-span-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-3">
                <h2 className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
                  <CreditCard className="h-4 w-4 text-indigo-600" />
                  Submit Electronic Prior Auth (278)
                </h2>
                <form onSubmit={handleCreatePriorAuth} className="space-y-2.5 text-xs">
                  <input
                    required
                    placeholder="Patient Name"
                    value={paName}
                    onChange={(e) => setPaName(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
                  />
                  <div className="grid grid-cols-2 gap-2">
                    <input
                      required
                      placeholder="Payer"
                      value={paPayer}
                      onChange={(e) => setPaPayer(e.target.value)}
                      className="rounded-lg border border-slate-300 px-2.5 py-1.5"
                    />
                    <input
                      required
                      placeholder="Member ID"
                      value={paMemberId}
                      onChange={(e) => setPaMemberId(e.target.value)}
                      className="rounded-lg border border-slate-300 px-2.5 py-1.5 font-mono uppercase"
                    />
                  </div>
                  <input
                    required
                    placeholder="Procedure Name"
                    value={paProcedure}
                    onChange={(e) => setPaProcedure(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
                  />
                  <div className="grid grid-cols-2 gap-2">
                    <input
                      required
                      placeholder="CPT (e.g. 73721)"
                      value={paCpt}
                      onChange={(e) => setPaCpt(e.target.value)}
                      className="rounded-lg border border-slate-300 px-2.5 py-1.5 font-mono"
                    />
                    <input
                      required
                      placeholder="ICD-10 (e.g. M25.561)"
                      value={paIcd}
                      onChange={(e) => setPaIcd(e.target.value)}
                      className="rounded-lg border border-slate-300 px-2.5 py-1.5 font-mono"
                    />
                  </div>
                  <textarea
                    rows={3}
                    required
                    placeholder="Clinical justification..."
                    value={paJustification}
                    onChange={(e) => setPaJustification(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 p-2"
                  />
                  <button
                    type="submit"
                    disabled={!policy?.can_manage_prior_auth}
                    className="w-full rounded-lg bg-indigo-600 py-2 font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
                  >
                    Submit Prior Auth Form
                  </button>
                </form>
              </div>

              <div className="lg:col-span-8 space-y-3">
                <h2 className="text-sm font-bold text-slate-900">
                  Prior Authorization Portal Queue ({priorAuths.length})
                </h2>
                {priorAuths.map((pa) => (
                  <div
                    key={pa.id}
                    className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs text-xs space-y-3"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-sm font-bold text-slate-900">
                            {pa.auth_reference}
                          </span>
                          <span className="font-semibold text-slate-800">{pa.procedure_name}</span>
                          <span className="rounded bg-indigo-50 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-indigo-800">
                            CPT {pa.cpt_code} / {pa.icd10_code}
                          </span>
                        </div>
                        <div className="text-[11px] text-slate-500">
                          {pa.patient_name} ({pa.member_id}) &middot; {pa.payer_name} &middot;{" "}
                          {pa.portal_name}
                        </div>
                      </div>

                      <div className="flex items-center gap-2">
                        {pa.payer_auth_number && (
                          <span className="rounded bg-emerald-50 px-2 py-0.5 font-mono text-[11px] font-bold text-emerald-800 border border-emerald-200">
                            {pa.payer_auth_number}
                          </span>
                        )}
                        <span
                          className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                            pa.status === "approved"
                              ? "bg-emerald-100 text-emerald-800"
                              : pa.status === "denied"
                              ? "bg-rose-100 text-rose-800"
                              : "bg-amber-100 text-amber-800"
                          }`}
                        >
                          {pa.status.replaceAll("_", " ")} (polls: {pa.poll_count})
                        </span>
                      </div>
                    </div>

                    <div className="space-y-1 rounded-xl bg-slate-50 p-2.5 text-[11px] text-slate-600">
                      {pa.status_history.map((h, i) => (
                        <div key={i}>
                          <span className="font-mono text-slate-400">
                            {new Date(h.timestamp).toLocaleTimeString()}
                          </span>{" "}
                          &middot; <strong>{h.status}</strong>: {h.note}
                        </div>
                      ))}
                    </div>

                    {pa.status !== "approved" && pa.status !== "denied" && policy?.can_manage_prior_auth && (
                      <div className="flex justify-end">
                        <button
                          type="button"
                          onClick={() => void handlePollPriorAuth(pa.id)}
                          className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 font-semibold text-indigo-800 hover:bg-indigo-100"
                        >
                          <RefreshCw className="h-3.5 w-3.5" /> Poll Payer Portal Status
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 4: N8N STREAM */}
      {activeTab === "events" && (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
              <Workflow className="h-4 w-4 text-orange-500" />
              Module 3 n8n Revenue Cycle Automation Stream
            </h2>
            <span className="text-[11px] text-slate-500">
              Target: http://localhost:5678/webhook/revenue-cycle
            </span>
          </div>
          {events.length === 0 ? (
            <p className="text-xs text-slate-500">No billing events emitted yet.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 text-[11px] uppercase text-slate-500">
                  <tr>
                    <th className="py-2 pr-4">Time</th>
                    <th className="py-2 pr-4">Event Type</th>
                    <th className="py-2 pr-4">Delivery</th>
                    <th className="py-2">Summary</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {events.map((ev) => (
                    <tr key={ev.id}>
                      <td className="py-2 pr-4 text-slate-500 whitespace-nowrap">
                        {new Date(ev.created_at).toLocaleTimeString()}
                      </td>
                      <td className="py-2 pr-4 font-mono font-medium text-slate-800">
                        {ev.event_type}
                      </td>
                      <td className="py-2 pr-4">
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                            ev.delivery_status === "dispatched" ||
                            ev.delivery_status === "callback_received"
                              ? "bg-emerald-100 text-emerald-800"
                              : "bg-amber-100 text-amber-800"
                          }`}
                        >
                          {ev.delivery_status}
                        </span>
                      </td>
                      <td className="py-2 text-slate-600">
                        {ev.response_body ||
                          JSON.stringify((ev.payload as Record<string, unknown>)?.data || {}).slice(
                            0,
                            120
                          )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
