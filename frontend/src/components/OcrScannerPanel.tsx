"use client";

import React, { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  FileText,
  ScanLine,
  Sparkles,
  Upload,
} from "lucide-react";
import { api } from "@/lib/api";
import type { OCRScanRecord } from "@/lib/types";

interface OcrScannerPanelProps {
  intakeSessionId?: string;
  patientId?: string;
  canVerify: boolean;
  onScanComplete: () => void;
}

const DOC_TYPES = [
  { value: "drivers_license", label: "Photo ID / Driver's License" },
  { value: "national_id", label: "National ID Card" },
  { value: "passport", label: "Passport" },
  { value: "insurance_card_front", label: "Insurance Card (Front)" },
  { value: "insurance_card_back", label: "Insurance Card (Back)" },
];

export function OcrScannerPanel({
  intakeSessionId,
  patientId,
  canVerify,
  onScanComplete,
}: OcrScannerPanelProps) {
  const [documentType, setDocumentType] = useState("drivers_license");
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [scanResult, setScanResult] = useState<OCRScanRecord | null>(null);
  const [editedFields, setEditedFields] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [showRawText, setShowRawText] = useState(false);

  const runScanWithFile = async (file: File, docType: string) => {
    setBusy(true);
    setError(null);
    setStatusMessage(null);
    setPreviewUrl(URL.createObjectURL(file));

    try {
      const result = await api.scanOcrDocument({
        file,
        documentType: docType,
        intakeSessionId,
        patientId,
      });
      setScanResult(result);
      setEditedFields({ ...result.extracted_fields });
      setStatusMessage(
        `Scanned via ${result.ocr_engine} (${Math.round(result.average_confidence * 100)}% avg confidence)`
      );
      onScanComplete();
    } catch (err) {
      setError(err instanceof Error ? err.message : "OCR scan failed");
    } finally {
      setBusy(false);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    void runScanWithFile(file, documentType);
  };

  const handleSampleScan = async (sampleDocType: string) => {
    setDocumentType(sampleDocType);
    setBusy(true);
    setError(null);
    try {
      const sampleFile = await api.fetchSampleCardFile(sampleDocType);
      await runScanWithFile(sampleFile, sampleDocType);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate sample card");
      setBusy(false);
    }
  };

  const handleVerify = async () => {
    if (!scanResult) return;
    setBusy(true);
    setError(null);
    try {
      const verified = await api.verifyOcrScan(scanResult.id, {
        verified_fields: editedFields,
        apply_to_patient: true,
        intake_session_id: intakeSessionId,
        patient_id: patientId,
      });
      setScanResult(verified);
      setStatusMessage("OCR fields verified and synced directly into PostgreSQL EHR.");
      onScanComplete();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="flex items-center gap-2 text-base font-semibold text-slate-900">
            <ScanLine className="h-4 w-4 text-teal-600" />
            OCR ID &amp; Insurance Card Scanner
          </h3>
          <p className="text-xs text-slate-500">
            Extracts structured fields with RapidOCR and syncs verified attributes to the EHR.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={busy || !canVerify}
            onClick={() => void handleSampleScan("drivers_license")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-teal-200 bg-teal-50 px-2.5 py-1.5 text-xs font-medium text-teal-800 hover:bg-teal-100 disabled:opacity-50"
          >
            <Sparkles className="h-3.5 w-3.5" />
            Scan Sample Driver&apos;s License
          </button>
          <button
            type="button"
            disabled={busy || !canVerify}
            onClick={() => void handleSampleScan("insurance_card_front")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-blue-200 bg-blue-50 px-2.5 py-1.5 text-xs font-medium text-blue-800 hover:bg-blue-100 disabled:opacity-50"
          >
            <Sparkles className="h-3.5 w-3.5" />
            Scan Sample Insurance Card
          </button>
        </div>
      </div>

      {!canVerify && (
        <div className="mb-4 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">
          Your active role does not hold OCR scan/verification authority (`can_verify_ocr`). Switch
          to Front Desk Registrar, Billing Specialist, Physician, or Super Admin to scan cards.
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-12">
        <div className="md:col-span-5 space-y-3">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Document Type
            </label>
            <select
              value={documentType}
              onChange={(e) => setDocumentType(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-800"
            >
              {DOC_TYPES.map((dt) => (
                <option key={dt.value} value={dt.value}>
                  {dt.label}
                </option>
              ))}
            </select>
          </div>

          <label className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 p-4 text-center transition hover:border-teal-400 hover:bg-teal-50/40 cursor-pointer">
            <Upload className="mb-2 h-6 w-6 text-slate-400" />
            <span className="text-xs font-semibold text-slate-700">
              {busy ? "Running RapidOCR extraction..." : "Upload Photo ID or Insurance Card"}
            </span>
            <span className="mt-1 text-[11px] text-slate-500">PNG, JPG, or WEBP</span>
            <input
              type="file"
              accept="image/*"
              disabled={busy || !canVerify}
              onChange={handleFileChange}
              className="hidden"
            />
          </label>

          {previewUrl && (
            <div className="overflow-hidden rounded-xl border border-slate-200 bg-slate-100">
              <img
                src={previewUrl}
                alt="Scanned document preview"
                className="max-h-56 w-full object-contain"
              />
            </div>
          )}
        </div>

        <div className="md:col-span-7 space-y-3">
          {error && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
              {error}
            </div>
          )}
          {statusMessage && (
            <div className="flex items-center gap-2 rounded-xl border border-teal-200 bg-teal-50 p-3 text-xs text-teal-800">
              <CheckCircle2 className="h-4 w-4 shrink-0 text-teal-600" />
              <span>{statusMessage}</span>
            </div>
          )}

          {scanResult ? (
            <div className="space-y-3 rounded-xl border border-slate-200 bg-slate-50/70 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-semibold text-slate-800">
                    Extracted Fields
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                      scanResult.verification_status === "verified"
                        ? "bg-emerald-100 text-emerald-800"
                        : scanResult.needs_manual_review
                        ? "bg-amber-100 text-amber-800"
                        : "bg-teal-100 text-teal-800"
                    }`}
                  >
                    {scanResult.verification_status === "verified"
                      ? "Verified & Synced"
                      : scanResult.needs_manual_review
                      ? "Needs Review"
                      : "High Confidence"}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => setShowRawText((v) => !v)}
                  className="inline-flex items-center gap-1 text-xs font-medium text-slate-600 hover:text-slate-900"
                >
                  <FileText className="h-3.5 w-3.5" />
                  {showRawText ? "Hide Raw OCR" : "View Raw OCR"}
                </button>
              </div>

              {scanResult.needs_manual_review && scanResult.verification_status !== "verified" && (
                <div className="flex items-center gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-[11px] text-amber-800">
                  <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                  Review highlighted fields before applying to the EHR patient chart.
                </div>
              )}

              <div className="grid gap-2.5 sm:grid-cols-2">
                {Object.entries(editedFields).map(([key, val]) => {
                  const conf = scanResult.field_confidences[key];
                  return (
                    <div key={key} className="rounded-lg border border-slate-200 bg-white p-2.5">
                      <div className="mb-1 flex items-center justify-between">
                        <label className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                          {key.replaceAll("_", " ")}
                        </label>
                        {typeof conf === "number" && (
                          <span
                            className={`text-[10px] font-semibold ${
                              conf >= 0.85 ? "text-emerald-600" : "text-amber-600"
                            }`}
                          >
                            {Math.round(conf * 100)}%
                          </span>
                        )}
                      </div>
                      <input
                        type="text"
                        value={val}
                        onChange={(e) =>
                          setEditedFields((prev) => ({ ...prev, [key]: e.target.value }))
                        }
                        className="w-full rounded border border-slate-200 px-2 py-1 text-xs text-slate-900 focus:border-teal-500 focus:outline-none"
                      />
                    </div>
                  );
                })}
              </div>

              {showRawText && (
                <pre className="max-h-40 overflow-auto rounded-lg bg-slate-900 p-3 text-[11px] text-slate-100">
                  {scanResult.raw_text || "(No raw OCR lines returned)"}
                </pre>
              )}

              <div className="flex justify-end pt-1">
                <button
                  type="button"
                  disabled={busy || !canVerify}
                  onClick={() => void handleVerify()}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-4 py-2 text-xs font-semibold text-white shadow-xs hover:bg-teal-700 disabled:opacity-50"
                >
                  <CheckCircle2 className="h-4 w-4" />
                  Verify &amp; Apply to Patient EHR
                </button>
              </div>
            </div>
          ) : (
            <div className="flex h-full min-h-[220px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50 p-6 text-center">
              <ScanLine className="mb-2 h-8 w-8 text-slate-300" />
              <p className="text-xs font-medium text-slate-600">
                Upload an ID or insurance card — or click one of the sample scan buttons above — to
                inspect live RapidOCR extraction.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
