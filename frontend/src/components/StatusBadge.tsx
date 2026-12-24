import React from "react";

const STYLES: Record<string, string> = {
  confirmed: "bg-green-50 text-[#16A34A] border-green-200",
  completed: "bg-teal-50 text-[#0D9488] border-teal-200",
  verified: "bg-green-50 text-[#16A34A] border-green-200",
  requested: "bg-amber-50 text-[#D97706] border-amber-200",
  pending: "bg-amber-50 text-[#D97706] border-amber-200",
  rescheduled: "bg-sky-50 text-[#102A43] border-sky-200",
  cancelled: "bg-slate-100 text-[#627D98] border-slate-200",
  rejected: "bg-red-50 text-[#DC2626] border-red-200",
  failed: "bg-red-50 text-[#DC2626] border-red-200",
  model_unavailable: "bg-amber-50 text-[#D97706] border-amber-200",
  unpaid: "bg-slate-100 text-[#627D98] border-slate-200",
};

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const cls = STYLES[status] || "bg-slate-100 text-[#243B53] border-slate-200";
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border capitalize ${cls}`}>
      {status.replace(/_/g, " ")}
    </span>
  );
};
