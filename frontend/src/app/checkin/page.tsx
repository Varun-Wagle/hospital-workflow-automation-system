"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  CheckCircle2,
  ClipboardCheck,
  HeartPulse,
  Plus,
  ShieldCheck,
  Trash2,
  User,
} from "lucide-react";
import { SignaturePad } from "@/components/SignaturePad";
import { api } from "@/lib/api";

function PreCheckInContent() {
  const searchParams = useSearchParams();
  const initialToken = searchParams.get("token") || "";

  const [step, setStep] = useState(1);
  const [inviteToken, setInviteToken] = useState(initialToken);
  const [inviteInfo, setInviteInfo] = useState<{
    department: string;
    visit_type: string;
    assigned_clinician?: string | null;
  } | null>(null);
  const [tokenLookupError, setTokenLookupError] = useState<string | null>(null);

  // Step 1: Demographics
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [dob, setDob] = useState("1990-05-15");
  const [gender, setGender] = useState("prefer_not_to_say");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [language, setLanguage] = useState("English");
  const [address1, setAddress1] = useState("");
  const [city, setCity] = useState("");
  const [stateCode, setStateCode] = useState("");
  const [postalCode, setPostalCode] = useState("");
  const [emergencyName, setEmergencyName] = useState("");
  const [emergencyRelation, setEmergencyRelation] = useState("Spouse");
  const [emergencyPhone, setEmergencyPhone] = useState("");

  // Step 2: Medical History
  const [reasonForVisit, setReasonForVisit] = useState("");
  const [painLevel, setPainLevel] = useState(2);
  const [allergies, setAllergies] = useState([{ substance: "", reaction: "", severity: "moderate" }]);
  const [medications, setMedications] = useState([{ name: "", dosage: "", frequency: "" }]);
  const [conditionsInput, setConditionsInput] = useState("");
  const [smokingStatus, setSmokingStatus] = useState("never");
  const [alcoholUse, setAlcoholUse] = useState("none");

  // Step 3: Insurance (optional)
  const [includeInsurance, setIncludeInsurance] = useState(true);
  const [payerName, setPayerName] = useState("");
  const [memberId, setMemberId] = useState("");
  const [groupNumber, setGroupNumber] = useState("");
  const [planType, setPlanType] = useState("PPO");

  // Step 4: Consents & Signature
  const [acceptHipaa, setAcceptHipaa] = useState(true);
  const [acceptTreatment, setAcceptTreatment] = useState(true);
  const [acceptFinancial, setAcceptFinancial] = useState(true);
  const [signatureDataUrl, setSignatureDataUrl] = useState("");

  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [receipt, setReceipt] = useState<{
    mrn: string;
    invite_token: string;
    ehr_external_id?: string | null;
    ehr_sync_status: string;
  } | null>(null);

  const loadTokenDetails = async (code: string) => {
    if (!code.trim()) {
      setInviteInfo(null);
      setTokenLookupError(null);
      return;
    }
    try {
      const info = await api.lookupPreCheckInInvite(code.trim());
      setInviteInfo(info);
      setTokenLookupError(null);
      const parts = info.patient_name_hint.trim().split(" ");
      if (!firstName && parts.length > 0) setFirstName(parts[0]);
      if (!lastName && parts.length > 1) setLastName(parts.slice(1).join(" "));
      if (!phone && info.patient_phone_hint) setPhone(info.patient_phone_hint);
      if (!email && info.patient_email_hint) setEmail(info.patient_email_hint);
    } catch {
      setInviteInfo(null);
      setTokenLookupError("Token not found — you can still submit as a walk-in patient.");
    }
  };

  useEffect(() => {
    if (initialToken) {
      void loadTokenDetails(initialToken);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialToken]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!signatureDataUrl) {
      setSubmitError("Please provide your digital signature before submitting.");
      return;
    }
    setSubmitting(true);
    setSubmitError(null);

    const signerName = `${firstName} ${lastName}`.trim() || "Patient";
    const consents = [];
    if (acceptHipaa) {
      consents.push({
        consent_type: "hipaa_privacy",
        accepted: true,
        signer_name: signerName,
        signature_data_url: signatureDataUrl,
      });
    }
    if (acceptTreatment) {
      consents.push({
        consent_type: "treatment_consent",
        accepted: true,
        signer_name: signerName,
        signature_data_url: signatureDataUrl,
      });
    }
    if (acceptFinancial) {
      consents.push({
        consent_type: "financial_responsibility",
        accepted: true,
        signer_name: signerName,
        signature_data_url: signatureDataUrl,
      });
    }

    try {
      const result = await api.submitPreCheckIn({
        invite_token: inviteInfo ? inviteToken.trim() : undefined,
        department: inviteInfo?.department || "Outpatient General Medicine",
        visit_type: inviteInfo?.visit_type || "New Patient Consultation",
        demographics: {
          first_name: firstName.trim(),
          last_name: lastName.trim(),
          date_of_birth: dob,
          gender,
          phone: phone.trim(),
          email: email.trim() || null,
          preferred_language: language,
          address_line1: address1.trim(),
          city: city.trim(),
          state: stateCode.trim(),
          postal_code: postalCode.trim(),
          emergency_contact_name: emergencyName.trim(),
          emergency_contact_relation: emergencyRelation.trim(),
          emergency_contact_phone: emergencyPhone.trim(),
        },
        medical_history: {
          allergies: allergies.filter((a) => a.substance.trim()),
          medications: medications.filter((m) => m.name.trim()),
          chronic_conditions: conditionsInput
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean),
          surgical_history: [],
          family_history: [],
          smoking_status: smokingStatus,
          alcohol_use: alcoholUse,
          reason_for_visit: reasonForVisit.trim(),
          pain_level: painLevel,
        },
        insurance:
          includeInsurance && payerName.trim() && memberId.trim()
            ? {
                payer_name: payerName.trim(),
                member_id: memberId.trim(),
                group_number: groupNumber.trim() || null,
                plan_type: planType,
                policy_holder_name: signerName,
                relationship_to_insured: "self",
                is_primary: true,
              }
            : null,
        consents,
      });
      setReceipt(result);
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : "Pre-check-in submission failed");
    } finally {
      setSubmitting(false);
    }
  };

  if (receipt) {
    return (
      <div className="mx-auto max-w-xl rounded-2xl border border-emerald-200 bg-white p-6 text-center shadow-sm">
        <div className="mx-auto mb-3 flex h-14 w-14 items-center justify-center rounded-full bg-emerald-100 text-emerald-700">
          <CheckCircle2 className="h-8 w-8" />
        </div>
        <h1 className="text-xl font-bold text-slate-900">Digital Pre-Check-In Complete</h1>
        <p className="mt-1 text-xs text-slate-500">
          Your demographics, medical history, and signed consents have been synced to the hospital
          Electronic Health Record.
        </p>

        <div className="mt-5 grid gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-left text-xs sm:grid-cols-2">
          <div>
            <div className="text-slate-400">Medical Record Number</div>
            <div className="font-mono text-sm font-bold text-slate-900">{receipt.mrn}</div>
          </div>
          <div>
            <div className="text-slate-400">Check-In Code</div>
            <div className="font-mono text-sm font-bold text-teal-700">{receipt.invite_token}</div>
          </div>
          <div>
            <div className="text-slate-400">EHR Sync Status</div>
            <div className="font-semibold text-emerald-700">
              {receipt.ehr_sync_status.toUpperCase()} ({receipt.ehr_external_id})
            </div>
          </div>
          <div>
            <div className="text-slate-400">Next Step at Arrival</div>
            <div className="font-medium text-slate-800">Quick ID/Insurance scan at desk</div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-lg font-bold text-slate-900">Mobile Patient Pre-Check-In</h1>
            <p className="text-xs text-slate-500">
              Skip the paper clipboard — your answers sync directly into your EHR before arrival.
            </p>
          </div>
          <div className="flex items-center gap-1.5">
            <input
              type="text"
              placeholder="Invite code (e.g. CHK-2048B)"
              value={inviteToken}
              onChange={(e) => setInviteToken(e.target.value)}
              className="w-40 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-mono uppercase"
            />
            <button
              type="button"
              onClick={() => void loadTokenDetails(inviteToken)}
              className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
            >
              Load
            </button>
          </div>
        </div>

        {inviteInfo && (
          <div className="mt-3 rounded-xl border border-teal-200 bg-teal-50 px-3 py-2 text-xs text-teal-900">
            Scheduled Visit: <strong>{inviteInfo.department}</strong> &middot; {inviteInfo.visit_type}
            {inviteInfo.assigned_clinician ? ` · ${inviteInfo.assigned_clinician}` : ""}
          </div>
        )}
        {tokenLookupError && (
          <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
            {tokenLookupError}
          </div>
        )}

        {/* Stepper */}
        <div className="mt-4 grid grid-cols-4 gap-2">
          {[
            { num: 1, label: "Demographics", icon: User },
            { num: 2, label: "Med History", icon: HeartPulse },
            { num: 3, label: "Insurance", icon: ClipboardCheck },
            { num: 4, label: "Consent Sign", icon: ShieldCheck },
          ].map((s) => {
            const Icon = s.icon;
            const active = step === s.num;
            const done = step > s.num;
            return (
              <button
                key={s.num}
                type="button"
                onClick={() => setStep(s.num)}
                className={`flex items-center justify-center gap-1.5 rounded-xl border px-2 py-2 text-xs font-semibold transition ${
                  active
                    ? "border-teal-600 bg-teal-600 text-white"
                    : done
                    ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                    : "border-slate-200 bg-slate-50 text-slate-600"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">{s.label}</span>
                <span className="sm:hidden">{s.num}</span>
              </button>
            );
          })}
        </div>
      </div>

      <form onSubmit={handleSubmit} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs space-y-5">
        {step === 1 && (
          <div className="space-y-4">
            <h2 className="text-sm font-bold text-slate-900">1. Patient Demographics &amp; Emergency Contact</h2>
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-600">First Name *</label>
                <input
                  required
                  value={firstName}
                  onChange={(e) => setFirstName(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-600">Last Name *</label>
                <input
                  required
                  value={lastName}
                  onChange={(e) => setLastName(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-600">Date of Birth *</label>
                <input
                  required
                  type="date"
                  value={dob}
                  onChange={(e) => setDob(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-600">Gender</label>
                <select
                  value={gender}
                  onChange={(e) => setGender(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                >
                  <option value="female">Female</option>
                  <option value="male">Male</option>
                  <option value="other">Non-binary / Other</option>
                  <option value="prefer_not_to_say">Prefer not to say</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-600">Mobile Phone *</label>
                <input
                  required
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+1-555-0100"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-600">Email</label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-medium text-slate-600">Street Address</label>
                <input
                  value={address1}
                  onChange={(e) => setAddress1(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-600">City</label>
                <input
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-600">State</label>
                  <input
                    value={stateCode}
                    onChange={(e) => setStateCode(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-600">ZIP</label>
                  <input
                    value={postalCode}
                    onChange={(e) => setPostalCode(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                  />
                </div>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-600">
                  Emergency Contact Name
                </label>
                <input
                  value={emergencyName}
                  onChange={(e) => setEmergencyName(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-600">
                  Emergency Contact Phone
                </label>
                <input
                  value={emergencyPhone}
                  onChange={(e) => setEmergencyPhone(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-600">
                  Relationship
                </label>
                <input
                  value={emergencyRelation}
                  onChange={(e) => setEmergencyRelation(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-600">
                  Preferred Language
                </label>
                <input
                  value={language}
                  onChange={(e) => setLanguage(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                />
              </div>
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="space-y-4">
            <h2 className="text-sm font-bold text-slate-900">2. Medical History &amp; Reason for Visit</h2>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Reason for Visit</label>
              <textarea
                rows={2}
                value={reasonForVisit}
                onChange={(e) => setReasonForVisit(e.target.value)}
                placeholder="Describe symptoms or appointment purpose..."
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">
                Current Pain Level: <strong>{painLevel} / 10</strong>
              </label>
              <input
                type="range"
                min={0}
                max={10}
                value={painLevel}
                onChange={(e) => setPainLevel(Number(e.target.value))}
                className="w-full accent-teal-600"
              />
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <label className="text-xs font-semibold text-slate-700">Allergies</label>
                <button
                  type="button"
                  onClick={() =>
                    setAllergies((prev) => [...prev, { substance: "", reaction: "", severity: "moderate" }])
                  }
                  className="inline-flex items-center gap-1 text-xs font-medium text-teal-700"
                >
                  <Plus className="h-3.5 w-3.5" /> Add Allergy
                </button>
              </div>
              {allergies.map((a, idx) => (
                <div key={idx} className="grid grid-cols-12 gap-2">
                  <input
                    placeholder="Substance (e.g. Penicillin)"
                    value={a.substance}
                    onChange={(e) => {
                      const next = [...allergies];
                      next[idx].substance = e.target.value;
                      setAllergies(next);
                    }}
                    className="col-span-5 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
                  />
                  <input
                    placeholder="Reaction"
                    value={a.reaction}
                    onChange={(e) => {
                      const next = [...allergies];
                      next[idx].reaction = e.target.value;
                      setAllergies(next);
                    }}
                    className="col-span-4 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
                  />
                  <select
                    value={a.severity}
                    onChange={(e) => {
                      const next = [...allergies];
                      next[idx].severity = e.target.value;
                      setAllergies(next);
                    }}
                    className="col-span-2 rounded-lg border border-slate-300 px-1.5 py-1.5 text-xs"
                  >
                    <option value="mild">Mild</option>
                    <option value="moderate">Moderate</option>
                    <option value="severe">Severe</option>
                  </select>
                  <button
                    type="button"
                    onClick={() => setAllergies((prev) => prev.filter((_, i) => i !== idx))}
                    className="col-span-1 flex items-center justify-center text-slate-400 hover:text-rose-600"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <label className="text-xs font-semibold text-slate-700">Current Medications</label>
                <button
                  type="button"
                  onClick={() =>
                    setMedications((prev) => [...prev, { name: "", dosage: "", frequency: "" }])
                  }
                  className="inline-flex items-center gap-1 text-xs font-medium text-teal-700"
                >
                  <Plus className="h-3.5 w-3.5" /> Add Medication
                </button>
              </div>
              {medications.map((m, idx) => (
                <div key={idx} className="grid grid-cols-12 gap-2">
                  <input
                    placeholder="Medication Name"
                    value={m.name}
                    onChange={(e) => {
                      const next = [...medications];
                      next[idx].name = e.target.value;
                      setMedications(next);
                    }}
                    className="col-span-5 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
                  />
                  <input
                    placeholder="Dosage"
                    value={m.dosage}
                    onChange={(e) => {
                      const next = [...medications];
                      next[idx].dosage = e.target.value;
                      setMedications(next);
                    }}
                    className="col-span-3 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
                  />
                  <input
                    placeholder="Frequency"
                    value={m.frequency}
                    onChange={(e) => {
                      const next = [...medications];
                      next[idx].frequency = e.target.value;
                      setMedications(next);
                    }}
                    className="col-span-3 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
                  />
                  <button
                    type="button"
                    onClick={() => setMedications((prev) => prev.filter((_, i) => i !== idx))}
                    className="col-span-1 flex items-center justify-center text-slate-400 hover:text-rose-600"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>

            <div className="grid gap-3 sm:grid-cols-3">
              <div className="sm:col-span-1">
                <label className="mb-1 block text-xs font-medium text-slate-600">Smoking</label>
                <select
                  value={smokingStatus}
                  onChange={(e) => setSmokingStatus(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs"
                >
                  <option value="never">Never</option>
                  <option value="former">Former</option>
                  <option value="current">Current</option>
                </select>
              </div>
              <div className="sm:col-span-1">
                <label className="mb-1 block text-xs font-medium text-slate-600">Alcohol Use</label>
                <select
                  value={alcoholUse}
                  onChange={(e) => setAlcoholUse(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs"
                >
                  <option value="none">None</option>
                  <option value="occasional">Occasional</option>
                  <option value="regular">Regular</option>
                </select>
              </div>
              <div className="sm:col-span-1">
                <label className="mb-1 block text-xs font-medium text-slate-600">
                  Chronic Conditions
                </label>
                <input
                  placeholder="Asthma, Diabetes..."
                  value={conditionsInput}
                  onChange={(e) => setConditionsInput(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs"
                />
              </div>
            </div>
          </div>
        )}

        {step === 3 && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold text-slate-900">3. Insurance Information</h2>
              <label className="inline-flex items-center gap-2 text-xs text-slate-600">
                <input
                  type="checkbox"
                  checked={includeInsurance}
                  onChange={(e) => setIncludeInsurance(e.target.checked)}
                />
                Provide insurance now (or scan card at front desk)
              </label>
            </div>
            {includeInsurance && (
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-600">
                    Insurance Payer
                  </label>
                  <input
                    value={payerName}
                    onChange={(e) => setPayerName(e.target.value)}
                    placeholder="e.g. Aetna / BlueCross"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-600">Member ID</label>
                  <input
                    value={memberId}
                    onChange={(e) => setMemberId(e.target.value)}
                    placeholder="e.g. BCB99482710"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-600">
                    Group Number
                  </label>
                  <input
                    value={groupNumber}
                    onChange={(e) => setGroupNumber(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-600">Plan Type</label>
                  <select
                    value={planType}
                    onChange={(e) => setPlanType(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                  >
                    <option value="PPO">PPO</option>
                    <option value="HMO">HMO</option>
                    <option value="EPO">EPO</option>
                    <option value="Medicare">Medicare</option>
                    <option value="Medicaid">Medicaid</option>
                  </select>
                </div>
              </div>
            )}
          </div>
        )}

        {step === 4 && (
          <div className="space-y-4">
            <h2 className="text-sm font-bold text-slate-900">4. Digital Consents &amp; Signature</h2>
            <div className="space-y-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
              <label className="flex items-start gap-2">
                <input
                  type="checkbox"
                  checked={acceptHipaa}
                  onChange={(e) => setAcceptHipaa(e.target.checked)}
                  className="mt-0.5"
                />
                <span>
                  <strong>HIPAA Notice of Privacy Practices:</strong> I acknowledge receipt of the
                  facility&apos;s HIPAA privacy notice governing protected health information.
                </span>
              </label>
              <label className="flex items-start gap-2">
                <input
                  type="checkbox"
                  checked={acceptTreatment}
                  onChange={(e) => setAcceptTreatment(e.target.checked)}
                  className="mt-0.5"
                />
                <span>
                  <strong>Consent for Outpatient Evaluation &amp; Treatment:</strong> I consent to
                  diagnostic examinations and clinical care ordered by the attending care team.
                </span>
              </label>
              <label className="flex items-start gap-2">
                <input
                  type="checkbox"
                  checked={acceptFinancial}
                  onChange={(e) => setAcceptFinancial(e.target.checked)}
                  className="mt-0.5"
                />
                <span>
                  <strong>Financial Responsibility &amp; Assignment of Benefits:</strong> I authorize
                  direct billing to my insurer and agree to applicable co-pays/deductibles.
                </span>
              </label>
            </div>

            <SignaturePad
              value={signatureDataUrl}
              onChange={setSignatureDataUrl}
              signerName={`${firstName} ${lastName}`.trim()}
            />
          </div>
        )}

        {submitError && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
            {submitError}
          </div>
        )}

        <div className="flex items-center justify-between border-t border-slate-100 pt-4">
          <button
            type="button"
            disabled={step === 1}
            onClick={() => setStep((s) => Math.max(1, s - 1))}
            className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-40"
          >
            Previous
          </button>

          {step < 4 ? (
            <button
              type="button"
              onClick={() => setStep((s) => Math.min(4, s + 1))}
              className="rounded-lg bg-teal-600 px-5 py-2 text-xs font-semibold text-white hover:bg-teal-700"
            >
              Continue
            </button>
          ) : (
            <button
              type="submit"
              disabled={submitting || (!acceptHipaa && !acceptTreatment && !acceptFinancial)}
              className="rounded-lg bg-emerald-600 px-5 py-2 text-xs font-semibold text-white shadow-xs hover:bg-emerald-700 disabled:opacity-50"
            >
              {submitting ? "Syncing to EHR..." : "Submit Pre-Check-In & Sync to EHR"}
            </button>
          )}
        </div>
      </form>
    </div>
  );
}

export default function MobilePreCheckInPage() {
  return (
    <Suspense fallback={<div className="p-6 text-xs text-slate-500">Loading check-in form...</div>}>
      <PreCheckInContent />
    </Suspense>
  );
}
