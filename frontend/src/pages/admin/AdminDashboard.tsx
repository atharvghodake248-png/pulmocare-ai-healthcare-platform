import React, { useEffect, useState } from "react";
import { apiRequest } from "../../api/client";

export const AdminDashboard: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest("/api/admin/dashboard")
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  if (error) return <div className="p-4 bg-red-50 text-[#DC2626] rounded-xl border border-red-200">{error}</div>;
  if (!data) return <div className="text-[#627D98]">Loading admin dashboard...</div>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#102A43]">Admin Overview</h1>
        <p className="text-sm text-[#627D98] mt-1">Platform-wide metrics, doctor verification queue, and payment summaries.</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="hc-card p-5">
          <p className="text-xs font-semibold text-[#627D98] uppercase tracking-wider">Registered Patients</p>
          <p className="text-3xl font-bold text-[#102A43] mt-1.5">{data.total_patients}</p>
        </div>
        <div className="hc-card p-5">
          <p className="text-xs font-semibold text-[#627D98] uppercase tracking-wider">Registered Doctors</p>
          <p className="text-3xl font-bold text-[#102A43] mt-1.5">{data.total_doctors}</p>
          <p className="text-xs text-[#D97706] font-medium mt-1">
            {data.pending_doctor_verifications} pending verification
          </p>
        </div>
        <div className="hc-card p-5">
          <p className="text-xs font-semibold text-[#627D98] uppercase tracking-wider">Today&apos;s Appointments</p>
          <p className="text-3xl font-bold text-[#0D9488] mt-1.5">{data.todays_appointments}</p>
        </div>
        <div className="hc-card p-5">
          <p className="text-xs font-semibold text-[#627D98] uppercase tracking-wider">Confirmed Revenue</p>
          <p className="text-2xl font-bold text-[#16A34A] mt-1.5">
            ₹{(data.payments_summary.online_confirmed_total + data.payments_summary.offline_confirmed_total).toFixed(2)}
          </p>
          <p className="text-xs text-[#627D98] mt-1">
            Online: ₹{data.payments_summary.online_confirmed_total.toFixed(2)} | Offline: ₹
            {data.payments_summary.offline_confirmed_total.toFixed(2)}
          </p>
        </div>
      </div>

      <div className="hc-card p-5">
        <h2 className="text-base font-semibold text-[#102A43] mb-3">Appointment Status Summary</h2>
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-3">
          {["requested", "confirmed", "rescheduled", "completed", "cancelled", "rejected"].map((st) => (
            <div key={st} className="p-3 rounded-lg bg-[#F5F8FC] border border-slate-200/80 text-center">
              <p className="text-xs uppercase font-medium text-[#627D98]">{st}</p>
              <p className="text-xl font-bold text-[#102A43] mt-1">
                {data.appointment_status_summary?.[st] || 0}
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
