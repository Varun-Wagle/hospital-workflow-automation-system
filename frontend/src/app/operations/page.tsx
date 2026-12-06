"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  Barcode,
  BedDouble,
  CheckCircle2,
  Package,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Thermometer,
  Truck,
  Workflow,
} from "lucide-react";
import { useAuth } from "@/components/AuthProvider";
import { api } from "@/lib/api";
import type {
  HospitalBed,
  HousekeepingTask,
  InventoryItem,
  PurchaseOrder,
  UtilityComplianceLog,
  WorkflowEvent,
} from "@/lib/types";

export default function OperationsPage() {
  const { user, policy } = useAuth();
  const [activeTab, setActiveTab] = useState<"inventory" | "beds" | "compliance" | "events">(
    "inventory"
  );
  const [loading, setLoading] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [inventory, setInventory] = useState<InventoryItem[]>([]);
  const [purchaseOrders, setPurchaseOrders] = useState<PurchaseOrder[]>([]);
  const [beds, setBeds] = useState<HospitalBed[]>([]);
  const [housekeeping, setHousekeeping] = useState<HousekeepingTask[]>([]);
  const [compliance, setCompliance] = useState<UtilityComplianceLog[]>([]);
  const [events, setEvents] = useState<WorkflowEvent[]>([]);

  // Scan input
  const [scanCode, setScanCode] = useState("RFID-8801-GLV");
  const [scanDelta, setScanDelta] = useState(-10);

  // Admit input
  const [admitName, setAdmitName] = useState("Elena Gilbert");

  // Telemetry form
  const [telCategory, setTelCategory] = useState<
    "vaccine_cold_chain" | "medical_gas" | "wastewater_effluent"
  >("vaccine_cold_chain");
  const [telSensor, setTelSensor] = useState("TEMP-FRIDGE-A1");
  const [telLocation, setTelLocation] = useState("Main Pharmacy Cold-Chain Vault");
  const [telParam, setTelParam] = useState("Vaccine Refrigerator Temperature");
  const [telValue, setTelValue] = useState("4.2");
  const [telUnit, setTelUnit] = useState("°C");

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [inv, pos, bds, evs, cmp] = await Promise.all([
        api.listInventory(),
        api.listPurchaseOrders(),
        api.listBeds(),
        api.listHousekeepingTasks(),
        api.listComplianceLogs(),
      ]);
      setInventory(inv);
      setPurchaseOrders(pos);
      setBeds(bds);
      setHousekeeping(evs);
      setCompliance(cmp);

      if (
        policy?.can_view_audit_logs ||
        policy?.can_manage_inventory ||
        policy?.can_manage_bed_discharge ||
        policy?.can_manage_facility_compliance
      ) {
        setEvents(await api.listOperationsEvents(25));
      } else {
        setEvents([]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load operations data");
    } finally {
      setLoading(false);
    }
  }, [policy]);

  useEffect(() => {
    if (user) {
      void loadAll();
    }
  }, [user, loadAll]);

  const handleScan = async (barcodeOrSku: string, delta: number) => {
    setError(null);
    try {
      const res = await api.scanInventory({ barcode_or_sku: barcodeOrSku, quantity_change: delta });
      if (res.purchase_order_triggered) {
        setBanner(
          `Scanned ${res.item.sku} -> Stock hit ${res.item.quantity_on_hand} (<= par ${res.item.par_level}). Auto-triggered ${res.purchase_order_triggered.po_number} to ${res.purchase_order_triggered.vendor_name}!`
        );
      } else {
        setBanner(
          `Scanned ${res.item.sku}: On-hand updated to ${res.item.quantity_on_hand} ${res.item.unit}.`
        );
      }
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Inventory scan failed");
    }
  };

  const handleReceivePo = async (poId: string) => {
    setError(null);
    try {
      const po = await api.receivePurchaseOrder(poId);
      setBanner(`Received ${po.po_number} (+${po.order_quantity} units added to stock).`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Receive PO failed");
    }
  };

  const handleAdmit = async (bedId: string) => {
    setError(null);
    try {
      const bed = await api.admitToBed(bedId, {
        patient_name: admitName || "Walk-In Admission",
        patient_mrn: "MRN-2026-NEW",
      });
      setBanner(`Admitted ${bed.current_patient_name} to bed ${bed.bed_code}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Admit failed");
    }
  };

  const handleDischarge = async (bedId: string) => {
    setError(null);
    try {
      const res = await api.dischargeBed(bedId, {
        priority: "standard",
        notes: "Patient discharged in EHR; sanitize room immediately.",
      });
      setBanner(
        `Discharged bed ${res.bed.bed_code} -> Triggered EVS task ${res.housekeeping_task.task_number} & updated bed dashboard.`
      );
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Discharge failed");
    }
  };

  const handleCompleteEvs = async (taskId: string) => {
    setError(null);
    try {
      const res = await api.completeHousekeepingTask(taskId);
      setBanner(`EVS completed ${res.housekeeping_task.task_number} -> Bed ${res.bed.bed_code} is now AVAILABLE.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "EVS completion failed");
    }
  };

  const submitTelemetry = async (
    category: "vaccine_cold_chain" | "medical_gas" | "wastewater_effluent",
    sensor: string,
    loc: string,
    param: string,
    val: number,
    unit: string
  ) => {
    setError(null);
    try {
      const log = await api.logUtilityTelemetry({
        category,
        sensor_id: sensor,
        location: loc,
        parameter_name: param,
        measured_value: val,
        unit,
      });
      setBanner(
        log.status === "excursion"
          ? `COMPLIANCE EXCURSION: ${log.parameter_name} = ${log.measured_value} ${log.unit} (Alert Escalated!)`
          : `Logged compliant reading: ${log.parameter_name} = ${log.measured_value} ${log.unit}.`
      );
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Compliance telemetry failed");
    }
  };

  const availableBeds = beds.filter((b) => b.status === "available").length;
  const occupiedBeds = beds.filter((b) => b.status === "occupied").length;
  const cleaningBeds = beds.filter((b) => b.status.startsWith("cleaning")).length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900">
            Module 5: Supply Chain, Pharmacy &amp; Facility Operations
          </h1>
          <p className="text-xs text-slate-500">
            Barcode/RFID par-level PO automation, real-time discharge-to-housekeeping bed board,
            and cold-chain / medical gas / effluent compliance logs.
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
          { id: "inventory", label: "Inventory & Auto-PO", icon: Package },
          { id: "beds", label: "Beds & Discharge-to-EVS", icon: BedDouble },
          { id: "compliance", label: "Utility & Compliance Logs", icon: Thermometer },
          { id: "events", label: `n8n Operations Stream (${events.length})`, icon: Workflow },
        ].map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id as typeof activeTab)}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                activeTab === tab.id
                  ? "bg-emerald-700 text-white"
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

      {/* TAB 1: INVENTORY & AUTO PO */}
      {activeTab === "inventory" && (
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="lg:col-span-7 space-y-4">
            {policy?.can_manage_inventory && (
              <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs text-xs">
                <Barcode className="h-4 w-4 text-emerald-700" />
                <input
                  value={scanCode}
                  onChange={(e) => setScanCode(e.target.value)}
                  placeholder="Barcode / RFID / SKU"
                  className="flex-1 rounded-lg border border-slate-300 px-3 py-1.5 font-mono uppercase"
                />
                <input
                  type="number"
                  value={scanDelta}
                  onChange={(e) => setScanDelta(Number(e.target.value))}
                  className="w-20 rounded-lg border border-slate-300 px-2.5 py-1.5"
                />
                <button
                  type="button"
                  onClick={() => void handleScan(scanCode, scanDelta)}
                  className="rounded-lg bg-emerald-700 px-4 py-1.5 font-semibold text-white hover:bg-emerald-800"
                >
                  Scan RFID / Adjust
                </button>
              </div>
            )}

            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-3">
              <h2 className="text-sm font-bold text-slate-900">
                Consumables &amp; Pharmacy Par-Level Stock ({inventory.length})
              </h2>
              <div className="space-y-2.5">
                {inventory.map((item) => {
                  const low = item.quantity_on_hand <= item.par_level;
                  const pct = Math.min(
                    100,
                    Math.round((item.quantity_on_hand / item.target_max_level) * 100)
                  );
                  return (
                    <div
                      key={item.id}
                      className={`rounded-xl border p-3 text-xs space-y-2 ${
                        low ? "border-amber-300 bg-amber-50/40" : "border-slate-200"
                      }`}
                    >
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div>
                          <div className="font-bold text-slate-900">{item.name}</div>
                          <div className="text-[11px] text-slate-500">
                            <span className="font-mono">{item.sku}</span> &middot;{" "}
                            <span className="font-mono">{item.barcode_rfid}</span> &middot;{" "}
                            {item.location}
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          <span
                            className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                              low
                                ? "bg-amber-100 text-amber-900"
                                : "bg-emerald-100 text-emerald-800"
                            }`}
                          >
                            {item.quantity_on_hand} / par {item.par_level} {item.unit}
                          </span>
                          {policy?.can_manage_inventory && (
                            <button
                              type="button"
                              onClick={() => void handleScan(item.barcode_rfid, -10)}
                              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-50"
                            >
                              Scan -10
                            </button>
                          )}
                        </div>
                      </div>
                      <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200">
                        <div
                          className={`h-full ${low ? "bg-amber-500" : "bg-emerald-600"}`}
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Purchase Orders */}
          <div className="lg:col-span-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-3 h-fit">
            <h2 className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
              <Truck className="h-4 w-4 text-emerald-700" />
              Automated Purchase Orders ({purchaseOrders.length})
            </h2>
            {purchaseOrders.length === 0 ? (
              <p className="py-8 text-center text-xs text-slate-400">
                No purchase orders triggered yet. Scan any item below its par level to trigger an
                automatic PO.
              </p>
            ) : (
              <div className="space-y-2.5 max-h-[420px] overflow-y-auto">
                {purchaseOrders.map((po) => (
                  <div
                    key={po.id}
                    className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs space-y-1.5"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono font-bold text-slate-900">{po.po_number}</span>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                          po.status === "received"
                            ? "bg-emerald-100 text-emerald-800"
                            : "bg-indigo-100 text-indigo-800"
                        }`}
                      >
                        {po.status}
                      </span>
                    </div>
                    <div className="font-semibold text-slate-800">
                      {po.order_quantity}x {po.item_name}
                    </div>
                    <div className="text-[11px] text-slate-500">
                      {po.vendor_name} &middot; Est. ${po.estimated_cost.toFixed(2)} &middot;
                      Trigger: {po.trigger_source}
                    </div>
                    {po.status === "ordered" && policy?.can_manage_inventory && (
                      <div className="pt-1 flex justify-end">
                        <button
                          type="button"
                          onClick={() => void handleReceivePo(po.id)}
                          className="rounded-lg bg-emerald-700 px-3 py-1 text-[11px] font-semibold text-white hover:bg-emerald-800"
                        >
                          Mark Received &amp; Restock
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: BEDS & DISCHARGE-TO-EVS */}
      {activeTab === "beds" && (
        <div className="space-y-5">
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-xs">
              <div className="text-emerald-700 font-medium">Available Beds</div>
              <div className="text-2xl font-bold text-emerald-900">{availableBeds}</div>
            </div>
            <div className="rounded-2xl border border-indigo-200 bg-indigo-50 p-4 text-xs">
              <div className="text-indigo-700 font-medium">Occupied Beds</div>
              <div className="text-2xl font-bold text-indigo-900">{occupiedBeds}</div>
            </div>
            <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs">
              <div className="text-amber-700 font-medium">Cleaning Pending (EVS)</div>
              <div className="text-2xl font-bold text-amber-900">{cleaningBeds}</div>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-12">
            <div className="lg:col-span-7 rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-sm font-bold text-slate-900">Real-Time Hospital Bed Board</h2>
                {policy?.can_manage_bed_discharge && (
                  <input
                    value={admitName}
                    onChange={(e) => setAdmitName(e.target.value)}
                    placeholder="Patient name for quick admit"
                    className="rounded-lg border border-slate-300 px-2.5 py-1 text-xs"
                  />
                )}
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                {beds.map((bed) => (
                  <div
                    key={bed.id}
                    className={`rounded-xl border p-3 text-xs space-y-2 ${
                      bed.status === "available"
                        ? "border-emerald-200 bg-emerald-50/40"
                        : bed.status === "occupied"
                        ? "border-indigo-200 bg-indigo-50/40"
                        : "border-amber-300 bg-amber-50/50"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-sm font-bold text-slate-900">
                        {bed.bed_code}
                      </span>
                      <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-700 border border-slate-200">
                        {bed.status.replaceAll("_", " ")}
                      </span>
                    </div>
                    <div className="text-[11px] text-slate-600">
                      {bed.ward} ({bed.bed_type})
                    </div>
                    {bed.current_patient_name && (
                      <div className="font-semibold text-slate-900">
                        Patient: {bed.current_patient_name}
                      </div>
                    )}
                    {policy?.can_manage_bed_discharge && (
                      <div className="pt-1">
                        {bed.status === "occupied" && (
                          <button
                            type="button"
                            onClick={() => void handleDischarge(bed.id)}
                            className="w-full rounded-lg bg-amber-600 py-1.5 font-semibold text-white hover:bg-amber-700"
                          >
                            Discharge Patient &rarr; Trigger EVS
                          </button>
                        )}
                        {bed.status === "available" && (
                          <button
                            type="button"
                            onClick={() => void handleAdmit(bed.id)}
                            className="w-full rounded-lg border border-indigo-300 bg-white py-1.5 font-semibold text-indigo-800 hover:bg-indigo-50"
                          >
                            Admit Patient
                          </button>
                        )}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>

            <div className="lg:col-span-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-3 h-fit">
              <h2 className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
                <Sparkles className="h-4 w-4 text-amber-600" />
                Environmental Services (EVS) Queue ({housekeeping.length})
              </h2>
              {housekeeping.length === 0 ? (
                <p className="py-8 text-center text-xs text-slate-400">
                  No housekeeping tasks triggered yet. Discharge an occupied bed to trigger EVS.
                </p>
              ) : (
                <div className="space-y-2.5 max-h-[420px] overflow-y-auto">
                  {housekeeping.map((t) => (
                    <div
                      key={t.id}
                      className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs space-y-1.5"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-mono font-bold text-slate-900">
                          {t.task_number} &middot; {t.bed_code}
                        </span>
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                            t.status === "completed"
                              ? "bg-emerald-100 text-emerald-800"
                              : "bg-amber-100 text-amber-900"
                          }`}
                        >
                          {t.status}
                        </span>
                      </div>
                      <div className="text-[11px] text-slate-600">
                        {t.ward} &middot; Triggered by {t.triggered_by_name}
                      </div>
                      {t.status !== "completed" && (
                        <div className="flex justify-end pt-1">
                          <button
                            type="button"
                            onClick={() => void handleCompleteEvs(t.id)}
                            className="rounded-lg bg-emerald-700 px-3 py-1 text-[11px] font-semibold text-white hover:bg-emerald-800"
                          >
                            Complete Sanitization &rarr; Bed Ready
                          </button>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: UTILITY & COMPLIANCE MONITORING */}
      {activeTab === "compliance" && (
        <div className="grid gap-6 lg:grid-cols-12">
          {policy?.can_manage_facility_compliance && (
            <div className="lg:col-span-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-3 text-xs h-fit">
              <h2 className="text-sm font-bold text-slate-900">Log Utility / Sensor Telemetry</h2>
              <select
                value={telCategory}
                onChange={(e) =>
                  setTelCategory(e.target.value as typeof telCategory)
                }
                className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
              >
                <option value="vaccine_cold_chain">Vaccine Cold-Chain (2–8 °C)</option>
                <option value="medical_gas">Medical Gas Pressure (50–55 PSI)</option>
                <option value="wastewater_effluent">Wastewater Effluent (6.5–8.5 pH)</option>
              </select>
              <input
                value={telSensor}
                onChange={(e) => setTelSensor(e.target.value)}
                placeholder="Sensor ID"
                className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 font-mono"
              />
              <input
                value={telLocation}
                onChange={(e) => setTelLocation(e.target.value)}
                placeholder="Location"
                className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
              />
              <input
                value={telParam}
                onChange={(e) => setTelParam(e.target.value)}
                placeholder="Parameter Name"
                className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
              />
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="number"
                  step="0.1"
                  value={telValue}
                  onChange={(e) => setTelValue(e.target.value)}
                  className="rounded-lg border border-slate-300 px-2.5 py-1.5"
                />
                <input
                  value={telUnit}
                  onChange={(e) => setTelUnit(e.target.value)}
                  className="rounded-lg border border-slate-300 px-2.5 py-1.5"
                />
              </div>
              <button
                type="button"
                onClick={() =>
                  void submitTelemetry(
                    telCategory,
                    telSensor,
                    telLocation,
                    telParam,
                    Number(telValue),
                    telUnit
                  )
                }
                className="w-full rounded-lg bg-slate-900 py-2 font-semibold text-white hover:bg-slate-800"
              >
                Record Regulatory Log
              </button>

              <div className="border-t border-slate-100 pt-3 space-y-2">
                <div className="text-[11px] font-semibold text-slate-500">Quick Sensor Presets</div>
                <button
                  type="button"
                  onClick={() =>
                    void submitTelemetry(
                      "vaccine_cold_chain",
                      "TEMP-FRIDGE-A1",
                      "Main Pharmacy Vault",
                      "Vaccine Refrigerator Temperature",
                      10.5,
                      "°C"
                    )
                  }
                  className="w-full rounded-lg border border-rose-200 bg-rose-50 py-1.5 font-semibold text-rose-800 hover:bg-rose-100"
                >
                  Simulate Cold-Chain Excursion (10.5 °C)
                </button>
                <button
                  type="button"
                  onClick={() =>
                    void submitTelemetry(
                      "medical_gas",
                      "GAS-O2-MANIFOLD",
                      "Central Oxygen Bulk",
                      "Medical Oxygen Line Pressure",
                      43.0,
                      "PSI"
                    )
                  }
                  className="w-full rounded-lg border border-amber-200 bg-amber-50 py-1.5 font-semibold text-amber-900 hover:bg-amber-100"
                >
                  Simulate Low O2 Pressure (43.0 PSI)
                </button>
              </div>
            </div>
          )}

          <div
            className={`${
              policy?.can_manage_facility_compliance ? "lg:col-span-8" : "lg:col-span-12"
            } space-y-3`}
          >
            <h2 className="text-sm font-bold text-slate-900">
              Regulatory Audit &amp; Telemetry Logs ({compliance.length})
            </h2>
            {compliance.map((c) => (
              <div
                key={c.id}
                className={`rounded-2xl border bg-white p-4 shadow-2xs text-xs space-y-1.5 ${
                  c.status === "excursion" ? "border-rose-400 bg-rose-50/30" : "border-slate-200"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    {c.status === "excursion" ? (
                      <ShieldAlert className="h-4 w-4 text-rose-600" />
                    ) : (
                      <AlertTriangle className="h-4 w-4 text-emerald-600 hidden" />
                    )}
                    <span className="font-bold text-slate-900">
                      {c.parameter_name}: {c.measured_value} {c.unit}
                    </span>
                    <span className="text-slate-500">
                      (Safe: {c.safe_min}–{c.safe_max} {c.unit})
                    </span>
                  </div>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                      c.status === "excursion"
                        ? "bg-rose-600 text-white"
                        : "bg-emerald-100 text-emerald-800"
                    }`}
                  >
                    {c.status}
                  </span>
                </div>
                <div className="text-[11px] text-slate-500">
                  <span className="font-mono">{c.log_number}</span> &middot; {c.sensor_id} &middot;{" "}
                  {c.location} &middot; {new Date(c.recorded_at).toLocaleString()}
                </div>
                {c.corrective_action && (
                  <div className="rounded-lg bg-rose-50 p-2 text-[11px] text-rose-800 border border-rose-200">
                    {c.corrective_action}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 4: N8N STREAM */}
      {activeTab === "events" && (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
              <Workflow className="h-4 w-4 text-orange-500" />
              Module 5 n8n Facility Operations Stream
            </h2>
            <span className="text-[11px] text-slate-500">
              Target: http://localhost:5678/webhook/facility-operations
            </span>
          </div>
          {events.length === 0 ? (
            <p className="text-xs text-slate-500">No operations events emitted yet.</p>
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
