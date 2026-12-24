import React, { useEffect, useState } from "react";
import { apiRequest } from "../../api/client";
import { StatusBadge } from "../../components/StatusBadge";

export const DoctorDashboard: React.FC = () => {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiRequest("/api/doctor/dashboard").then(setData).catch(() => {});
  }, []);

  if (!data) return <div className="text-[#627D98]">Loading doctor dashboard...</div>;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold text-[#102A43]">Welcome, {data.full_name}</h1>
          <p className="text-sm text-[#627D98] mt-0.5">{data.specialization} • Fee: ₹{data.consultation_fee}</p>
        </div>
        <StatusBadge status={data.verification_status} />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="hc-card p-5">
          <p className="text-xs text-[#627D98] uppercase font-semibold tracking-wider">Pending Requests</p>
          <p className="text-3xl font-bold text-[#D97706] mt-1.5">{data.pending_requests}</p>
        </div>
        <div className="hc-card p-5">
          <p className="text-xs text-[#627D98] uppercase font-semibold tracking-wider">Upcoming Confirmed</p>
          <p className="text-3xl font-bold text-[#0D9488] mt-1.5">{data.confirmed_upcoming}</p>
        </div>
        <div className="hc-card p-5">
          <p className="text-xs text-[#627D98] uppercase font-semibold tracking-wider">Assigned Patients</p>
          <p className="text-3xl font-bold text-[#102A43] mt-1.5">{data.total_patients}</p>
        </div>
        <div className="hc-card p-5">
          <p className="text-xs text-[#627D98] uppercase font-semibold tracking-wider">Average Rating</p>
          <p className="text-3xl font-bold text-[#102A43] mt-1.5">
            {data.average_rating.toFixed(1)}{" "}
            <span className="text-sm font-normal text-[#627D98]">({data.total_reviews})</span>
          </p>
        </div>
      </div>
    </div>
  );
};
