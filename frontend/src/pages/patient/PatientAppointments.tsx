import React, { useEffect, useState } from "react";
import { apiRequest, downloadProtectedFile } from "../../api/client";
import { StatusBadge } from "../../components/StatusBadge";
import { Modal } from "../../components/Modal";
import { ConfirmDialog } from "../../components/ConfirmDialog";

export const PatientAppointments: React.FC = () => {
  const [items, setItems] = useState<any[]>([]);
  const [payments, setPayments] = useState<any[]>([]);
  const [cancelId, setCancelId] = useState<number | null>(null);
  const [payModal, setPayModal] = useState<any | null>(null);
  const [reviewApt, setReviewApt] = useState<any | null>(null);
  const [rating, setRating] = useState(5);
  const [reviewText, setReviewText] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = () => {
    apiRequest<{ items: any[] }>("/api/patient/appointments").then((r) => setItems(r.items)).catch(() => {});
    apiRequest<{ items: any[] }>("/api/payments/my-payments").then((r) => setPayments(r.items)).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const startOnlinePay = async (aptId: number) => {
    setErr("");
    try {
      const intent = await apiRequest<any>("/api/payments/online/initiate", {
        method: "POST",
        body: JSON.stringify({ appointment_id: aptId }),
      });
      setPayModal(intent);
      load();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const verifySandbox = async () => {
    if (!payModal) return;
    setErr("");
    try {
      await apiRequest("/api/payments/online/sandbox-verify", {
        method: "POST",
        body: JSON.stringify({
          gateway_reference: payModal.gateway_reference,
          outcome: "succeeded",
          signature: payModal.sandbox_verify_signature,
        }),
      });
      setPayModal(null);
      setMsg("Payment verified and confirmed! Receipt is ready for download.");
      load();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const confirmCancel = async () => {
    if (!cancelId) return;
    await apiRequest(`/api/patient/appointments/${cancelId}/cancel`, { method: "POST" });
    setCancelId(null);
    setMsg("Appointment cancelled.");
    load();
  };

  const submitReview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!reviewApt) return;
    await apiRequest("/api/patient/reviews", {
      method: "POST",
      body: JSON.stringify({ appointment_id: reviewApt.id, rating, review_text: reviewText }),
    });
    setReviewApt(null);
    setMsg("Thank you for submitting your review.");
    load();
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-slate-900">My Appointments & Payments</h1>
      {msg && <div className="p-3 bg-emerald-50 text-emerald-700 rounded-lg text-sm border border-emerald-200">{msg}</div>}
      {err && <div className="p-3 bg-rose-50 text-rose-700 rounded-lg text-sm border border-rose-200">{err}</div>}

      <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
            <tr>
              <th className="px-4 py-3">Doctor</th>
              <th className="px-4 py-3">Date & Time</th>
              <th className="px-4 py-3">Fee & Payment</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {items.map((a) => (
              <tr key={a.id}>
                <td className="px-4 py-3">
                  <p className="font-semibold text-slate-900">{a.doctor_name}</p>
                  <p className="text-xs text-slate-500">{a.specialization}</p>
                </td>
                <td className="px-4 py-3 text-xs">{new Date(a.scheduled_start).toLocaleString()}</td>
                <td className="px-4 py-3 text-xs space-y-1">
                  <p>₹{a.fee_amount} ({a.consultation_type})</p>
                  <StatusBadge status={a.payment_status} />
                </td>
                <td className="px-4 py-3"><StatusBadge status={a.status} /></td>
                <td className="px-4 py-3 space-x-2 whitespace-nowrap">
                  {a.payment_status !== "confirmed" && !["cancelled", "rejected"].includes(a.status) && (
                    <button type="button" onClick={() => startOnlinePay(a.id)} className="px-2.5 py-1 rounded bg-teal-600 text-white text-xs">
                      Pay Online
                    </button>
                  )}
                  {a.payment_status === "confirmed" && a.payment_id && (
                    <button
                      type="button"
                      onClick={() => downloadProtectedFile(`/api/payments/${a.payment_id}/receipt`, `receipt_${a.payment_id}.html`)}
                      className="px-2.5 py-1 rounded bg-slate-800 text-white text-xs"
                    >
                      Receipt
                    </button>
                  )}
                  {!["completed", "cancelled", "rejected"].includes(a.status) && (
                    <button type="button" onClick={() => setCancelId(a.id)} className="px-2.5 py-1 rounded border border-rose-300 text-rose-700 text-xs">
                      Cancel
                    </button>
                  )}
                  {a.status === "completed" && !a.has_review && (
                    <button type="button" onClick={() => setReviewApt(a)} className="px-2.5 py-1 rounded border border-amber-400 text-amber-700 text-xs">
                      Rate Doctor
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Modal open={!!payModal} title="Sandbox Payment Gateway" onClose={() => setPayModal(null)}>
        {payModal && (
          <div className="space-y-4 text-sm">
            <p><strong>Gateway:</strong> {payModal.gateway_name}</p>
            <p><strong>Reference:</strong> <code className="text-xs">{payModal.gateway_reference}</code></p>
            <p><strong>Amount:</strong> {payModal.currency} {payModal.amount.toFixed(2)}</p>
            <p className="text-xs text-slate-600">{payModal.message}</p>
            {payModal.sandbox_verify_signature ? (
              <button
                type="button"
                onClick={verifySandbox}
                className="w-full py-2.5 rounded-lg bg-emerald-600 text-white font-semibold"
              >
                Simulate Verified Gateway Success
              </button>
            ) : (
              <p className="text-xs text-amber-700">Gateway requires external checkout/webhook configuration.</p>
            )}
          </div>
        )}
      </Modal>

      <ConfirmDialog
        open={cancelId !== null}
        title="Cancel Appointment"
        message="Are you sure you want to cancel this appointment?"
        confirmLabel="Yes, Cancel"
        onConfirm={confirmCancel}
        onCancel={() => setCancelId(null)}
      />

      <Modal open={!!reviewApt} title={`Rate ${reviewApt?.doctor_name || ""}`} onClose={() => setReviewApt(null)}>
        <form onSubmit={submitReview} className="space-y-3">
          <div>
            <label className="block text-sm font-medium mb-1">Rating (1–5)</label>
            <select value={rating} onChange={(e) => setRating(Number(e.target.value))} className="w-full px-3 py-2 border rounded-lg text-sm bg-white">
              {[5, 4, 3, 2, 1].map((n) => <option key={n} value={n}>{n} Stars</option>)}
            </select>
          </div>
          <textarea placeholder="Write your feedback..." value={reviewText} onChange={(e) => setReviewText(e.target.value)} className="w-full px-3 py-2 border rounded-lg text-sm" />
          <button type="submit" className="w-full py-2.5 rounded-lg bg-teal-600 text-white font-semibold text-sm">
            Submit Review
          </button>
        </form>
      </Modal>
    </div>
  );
};
