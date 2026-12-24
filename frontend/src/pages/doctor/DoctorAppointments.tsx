import React, { useEffect, useState } from "react";
import { Sparkles } from "lucide-react";
import { apiRequest } from "../../api/client";
import { StatusBadge } from "../../components/StatusBadge";
import { Modal } from "../../components/Modal";

export const DoctorAppointments: React.FC = () => {
  const [items, setItems] = useState<any[]>([]);
  const [suggestions, setSuggestions] = useState<any[]>([]);
  const [rescheduleApt, setRescheduleApt] = useState<any | null>(null);
  const [selectedStart, setSelectedStart] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = () => {
    apiRequest<{ items: any[] }>("/api/doctor/appointments")
      .then((res) => setItems(res.items))
      .catch((e) => setErr(e.message));
  };

  useEffect(() => {
    load();
  }, []);

  const doAction = async (id: number, action: string, extra: any = {}) => {
    setErr("");
    setMsg("");
    try {
      await apiRequest(`/api/doctor/appointments/${id}/action`, {
        method: "POST",
        body: JSON.stringify({ action, ...extra }),
      });
      setMsg(`Appointment #${id} updated (${action}).`);
      setRescheduleApt(null);
      load();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const recordOfflinePayment = async (aptId: number) => {
    setErr("");
    setMsg("");
    try {
      const res = await apiRequest<{ receipt_number: string }>("/api/payments/offline/record", {
        method: "POST",
        body: JSON.stringify({ appointment_id: aptId, payment_method: "offline_cash" }),
      });
      setMsg(`Offline payment confirmed. Receipt: ${res.receipt_number}`);
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const openRescheduleWithAI = async (apt: any) => {
    setRescheduleApt(apt);
    setSelectedStart(apt.scheduled_start.slice(0, 16));
    const res = await apiRequest<{ suggestions: any[] }>("/api/doctor/schedule-suggestions?duration_minutes=30");
    setSuggestions(res.suggestions);
  };

  return (
    <div className="space-y-5">
      <h1 className="text-2xl font-bold text-slate-900">Appointments & AI Schedule Suggestions</h1>
      {msg && <div className="p-3 bg-emerald-50 text-emerald-700 rounded-lg text-sm border border-emerald-200">{msg}</div>}
      {err && <div className="p-3 bg-rose-50 text-rose-700 rounded-lg text-sm border border-rose-200">{err}</div>}

      <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
            <tr>
              <th className="px-4 py-3">Patient</th>
              <th className="px-4 py-3">Schedule</th>
              <th className="px-4 py-3">Type & Fee</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {items.map((a) => (
              <tr key={a.id}>
                <td className="px-4 py-3">
                  <p className="font-semibold text-slate-900">{a.patient_name}</p>
                  <p className="text-xs text-slate-500">{a.reason || "General consultation"}</p>
                </td>
                <td className="px-4 py-3 text-xs text-slate-700">
                  {new Date(a.scheduled_start).toLocaleString()}
                </td>
                <td className="px-4 py-3 text-xs">
                  <span className="capitalize">{a.consultation_type}</span> • ₹{a.fee_amount}
                </td>
                <td className="px-4 py-3"><StatusBadge status={a.status} /></td>
                <td className="px-4 py-3 space-x-1.5 whitespace-nowrap">
                  {a.status === "requested" && (
                    <>
                      <button type="button" onClick={() => doAction(a.id, "confirm")} className="px-2.5 py-1 rounded bg-emerald-600 text-white text-xs">Accept</button>
                      <button type="button" onClick={() => doAction(a.id, "reject")} className="px-2.5 py-1 rounded bg-rose-600 text-white text-xs">Reject</button>
                    </>
                  )}
                  {(a.status === "confirmed" || a.status === "rescheduled") && (
                    <button type="button" onClick={() => doAction(a.id, "complete")} className="px-2.5 py-1 rounded bg-teal-600 text-white text-xs">Complete</button>
                  )}
                  {!["completed", "cancelled", "rejected"].includes(a.status) && (
                    <button type="button" onClick={() => openRescheduleWithAI(a)} className="px-2.5 py-1 rounded border border-slate-300 text-xs">Reschedule</button>
                  )}
                  {a.consultation_type === "offline" && a.status !== "rejected" && a.status !== "cancelled" && (
                    <button type="button" onClick={() => recordOfflinePayment(a.id)} className="px-2.5 py-1 rounded border border-teal-600 text-teal-700 text-xs">
                      Record Offline Pay
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Modal open={!!rescheduleApt} title="Reschedule Appointment (Review & Confirm)" onClose={() => setRescheduleApt(null)}>
        {rescheduleApt && (
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Chosen Date & Time</label>
              <input
                type="datetime-local"
                value={selectedStart}
                onChange={(e) => setSelectedStart(e.target.value)}
                className="w-full px-3 py-2 border rounded-lg text-sm"
              />
            </div>

            {suggestions.length > 0 && (
              <div>
                <p className="text-xs font-semibold text-teal-700 flex items-center gap-1 mb-2">
                  <Sparkles className="w-4 h-4" /> AI-Assisted Open Slot Suggestions (Click to select)
                </p>
                <div className="grid grid-cols-2 gap-2 max-h-40 overflow-y-auto">
                  {suggestions.map((s, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => setSelectedStart(s.suggested_start.slice(0, 16))}
                      className="p-2 text-xs text-left rounded-lg border border-slate-200 hover:border-teal-500 hover:bg-teal-50"
                    >
                      {new Date(s.suggested_start).toLocaleString()}
                    </button>
                  ))}
                </div>
              </div>
            )}

            <button
              type="button"
              onClick={() => doAction(rescheduleApt.id, "reschedule", { scheduled_start: selectedStart, duration_minutes: 30 })}
              className="w-full py-2.5 rounded-lg bg-teal-600 text-white font-semibold text-sm"
            >
              Confirm Reschedule
            </button>
          </div>
        )}
      </Modal>
    </div>
  );
};
