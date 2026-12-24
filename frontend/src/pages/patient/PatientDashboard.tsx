import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bot, Calendar, FileText, Search } from "lucide-react";
import { apiRequest } from "../../api/client";

export const PatientDashboard: React.FC = () => {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiRequest("/api/patient/dashboard").then(setData).catch(() => {});
  }, []);

  if (!data) return <div className="text-[#627D98]">Loading patient dashboard...</div>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#102A43]">Welcome, {data.full_name}</h1>
        <p className="text-sm text-[#627D98] mt-1">Manage your chest X-ray screenings, consultations, and health records.</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="hc-card p-5">
          <p className="text-xs text-[#627D98] uppercase font-semibold tracking-wider">Active Appointments</p>
          <p className="text-3xl font-bold text-[#0D9488] mt-1.5">{data.upcoming_appointments}</p>
        </div>
        <div className="hc-card p-5">
          <p className="text-xs text-[#627D98] uppercase font-semibold tracking-wider">X-Ray Analyses</p>
          <p className="text-3xl font-bold text-[#102A43] mt-1.5">{data.xray_analyses_count}</p>
        </div>
        <div className="hc-card p-5">
          <p className="text-xs text-[#627D98] uppercase font-semibold tracking-wider">Prescriptions</p>
          <p className="text-3xl font-bold text-[#102A43] mt-1.5">{data.prescriptions_count}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Link to="/patient/xray" className="hc-card p-5 hover:border-[#0D9488] transition-colors group">
          <div className="w-10 h-10 rounded-lg bg-[#F0FDFA] text-[#0D9488] flex items-center justify-center mb-3">
            <FileText className="w-5 h-5" />
          </div>
          <h2 className="font-semibold text-[#102A43] group-hover:text-[#0D9488] transition-colors">Upload Chest X-Ray</h2>
          <p className="text-xs text-[#627D98] mt-1">Top 5 preliminary AI findings across 15 thoracic labels.</p>
        </Link>
        <Link to="/patient/chatbot" className="hc-card p-5 hover:border-[#0D9488] transition-colors group">
          <div className="w-10 h-10 rounded-lg bg-[#F0FDFA] text-[#0D9488] flex items-center justify-center mb-3">
            <Bot className="w-5 h-5" />
          </div>
          <h2 className="font-semibold text-[#102A43] group-hover:text-[#0D9488] transition-colors">AI Health Assistant</h2>
          <p className="text-xs text-[#627D98] mt-1">Ask general health and wellness questions anytime.</p>
        </Link>
        <Link to="/patient/doctors" className="hc-card p-5 hover:border-[#0D9488] transition-colors group">
          <div className="w-10 h-10 rounded-lg bg-[#F0FDFA] text-[#0D9488] flex items-center justify-center mb-3">
            <Search className="w-5 h-5" />
          </div>
          <h2 className="font-semibold text-[#102A43] group-hover:text-[#0D9488] transition-colors">Find Verified Doctors</h2>
          <p className="text-xs text-[#627D98] mt-1">Search by specialization, location, fee, and rating.</p>
        </Link>
        <Link to="/patient/appointments" className="hc-card p-5 hover:border-[#0D9488] transition-colors group">
          <div className="w-10 h-10 rounded-lg bg-[#F0FDFA] text-[#0D9488] flex items-center justify-center mb-3">
            <Calendar className="w-5 h-5" />
          </div>
          <h2 className="font-semibold text-[#102A43] group-hover:text-[#0D9488] transition-colors">Appointments & Pay</h2>
          <p className="text-xs text-[#627D98] mt-1">Manage bookings, pay online, and download receipts.</p>
        </Link>
      </div>
    </div>
  );
};
