import React, { useEffect, useState } from "react";
import { apiRequest } from "../../api/client";
import { StatusBadge } from "../../components/StatusBadge";

type RecordTab = "patients" | "appointments" | "payments" | "prescriptions" | "reviews";

export const AdminRecords: React.FC = () => {
  const [tab, setTab] = useState<RecordTab>("patients");
  const [rows, setRows] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState("");

  const load = (targetTab: RecordTab) => {
    setErr("");
    setLoading(true);
    setRows([]);
    apiRequest<{ items: any[] }>(`/api/admin/${targetTab}?page_size=100`)
      .then((res) => setRows(res.items || []))
      .catch((e) => setErr(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load(tab);
  }, [tab]);

  const toggleUserActive = async (userId: number, current: boolean) => {
    await apiRequest(`/api/admin/users/${userId}/status?is_active=${!current}`, { method: "PATCH" });
    load(tab);
  };

  const formatTimestamp = (r: any) => {
    const raw = r.created_at || r.issued_at || r.scheduled_start || r.paid_at;
    return raw ? new Date(raw).toLocaleString() : "-";
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-[#102A43]">Records & Financial Management</h1>
        <p className="text-sm text-[#627D98] mt-1">Manage patients, appointments, payments, prescriptions, and reviews.</p>
      </div>

      <div className="flex flex-wrap gap-2">
        {(["patients", "appointments", "payments", "prescriptions", "reviews"] as const).map((t) => (
          <button
            key={t}
            type="button"
            onClick={() => setTab(t)}
            className={`px-4 py-2 rounded-lg text-sm font-semibold capitalize transition-colors ${
              tab === t
                ? "bg-[#0D9488] text-white shadow-sm"
                : "bg-white border border-slate-300 text-[#243B53] hover:bg-slate-50"
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {err && <div className="p-3 bg-red-50 text-[#DC2626] rounded-lg text-sm border border-red-200">{err}</div>}

      <div className="hc-card overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-[#F5F8FC] border-b border-slate-200 text-[#627D98] text-xs uppercase tracking-wider">
            <tr>
              <th className="px-4 py-3">ID</th>
              <th className="px-4 py-3">Details</th>
              <th className="px-4 py-3">Status / Metric</th>
              <th className="px-4 py-3">Action / Timestamp</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {loading ? (
              <tr>
                <td colSpan={4} className="px-4 py-8 text-center text-[#627D98]">Loading {tab}...</td>
              </tr>
            ) : rows.length === 0 ? (
              <tr>
                <td colSpan={4} className="px-4 py-8 text-center text-[#627D98]">No {tab} records found.</td>
              </tr>
            ) : (
              rows.map((r) => (
                <tr key={`${tab}-${r.id || r.patient_id}`} className="hover:bg-[#F5F8FC]/50">
                  <td className="px-4 py-3 font-mono text-xs text-[#627D98]">#{r.id || r.patient_id}</td>
                  <td className="px-4 py-3">
                    {tab === "patients" && (
                      <>
                        <p className="font-semibold text-[#102A43]">{r.full_name}</p>
                        <p className="text-xs text-[#627D98]">{r.email} • {r.city || "N/A"}</p>
                      </>
                    )}
                    {tab === "appointments" && (
                      <>
                        <p className="font-semibold text-[#102A43]">{r.patient_name} → {r.doctor_name}</p>
                        <p className="text-xs text-[#627D98]">
                          {r.scheduled_start ? new Date(r.scheduled_start).toLocaleString() : "-"} ({r.consultation_type})
                        </p>
                      </>
                    )}
                    {tab === "payments" && (
                      <>
                        <p className="font-semibold text-[#102A43]">
                          {r.currency || "INR"} {Number(r.amount || 0).toFixed(2)} ({r.payment_method || "unknown"})
                        </p>
                        <p className="text-xs text-[#627D98]">
                          Appointment #{r.appointment_id} • Ref: {r.gateway_reference || "N/A"}
                        </p>
                      </>
                    )}
                    {tab === "prescriptions" && (
                      <>
                        <p className="font-semibold text-[#102A43]">
                          {r.doctor_name || `Doctor #${r.doctor_id}`} → {r.patient_name || `Patient #${r.patient_id}`}
                        </p>
                        <p className="text-xs text-[#243B53] mt-0.5">
                          <strong>Diagnosis:</strong> {r.diagnosis_summary || "N/A"}
                        </p>
                        {r.medications_summary && (
                          <p className="text-xs text-[#627D98] mt-0.5">
                            <strong>Medications:</strong> {r.medications_summary}
                          </p>
                        )}
                      </>
                    )}
                    {tab === "reviews" && (
                      <p className="text-[#243B53]">Rating: {r.rating}/5 — {r.review_text || "No comment"}</p>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    {r.status ? (
                      <StatusBadge status={r.status} />
                    ) : r.is_active !== undefined ? (
                      <StatusBadge status={r.is_active ? "verified" : "cancelled"} />
                    ) : tab === "prescriptions" ? (
                      <span className="text-xs font-medium text-[#0D9488]">
                        {r.medications_count ?? 0} medication(s)
                      </span>
                    ) : (
                      "-"
                    )}
                  </td>
                  <td className="px-4 py-3 text-xs text-[#627D98]">
                    {tab === "patients" ? (
                      <button
                        type="button"
                        onClick={() => toggleUserActive(r.user_id, r.is_active)}
                        className="hc-btn-secondary px-2.5 py-1 text-xs"
                      >
                        {r.is_active ? "Deactivate" : "Activate"}
                      </button>
                    ) : (
                      formatTimestamp(r)
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
