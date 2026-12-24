import React, { useEffect, useState } from "react";
import { apiRequest } from "../../api/client";

export const PatientProfile: React.FC = () => {
  const [form, setForm] = useState<any>({});
  const [msg, setMsg] = useState("");

  useEffect(() => {
    apiRequest("/api/auth/patient-profile").then(setForm).catch(() => {});
  }, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    await apiRequest("/api/auth/patient-profile", {
      method: "PUT",
      body: JSON.stringify({
        full_name: form.full_name,
        phone: form.phone,
        blood_group: form.blood_group,
        city: form.city,
        address: form.address,
        emergency_contact_name: form.emergency_contact_name,
        emergency_contact_phone: form.emergency_contact_phone,
        medical_history_notes: form.medical_history_notes,
        allergies: form.allergies,
      }),
    });
    setMsg("Profile updated.");
  };

  return (
    <div className="max-w-2xl space-y-5">
      <h1 className="text-2xl font-bold text-slate-900">My Patient Profile</h1>
      {msg && <div className="p-3 bg-emerald-50 text-emerald-700 rounded-lg text-sm border border-emerald-200">{msg}</div>}
      <form onSubmit={save} className="bg-white p-5 rounded-xl border border-slate-200 space-y-3">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Full Name</label>
            <input value={form.full_name || ""} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Phone</label>
            <input value={form.phone || ""} onChange={(e) => setForm({ ...form, phone: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Blood Group</label>
            <input value={form.blood_group || ""} onChange={(e) => setForm({ ...form, blood_group: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">City</label>
            <input value={form.city || ""} onChange={(e) => setForm({ ...form, city: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
          </div>
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Allergies</label>
          <input value={form.allergies || ""} onChange={(e) => setForm({ ...form, allergies: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Medical History Notes</label>
          <textarea rows={3} value={form.medical_history_notes || ""} onChange={(e) => setForm({ ...form, medical_history_notes: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
        </div>
        <button type="submit" className="px-5 py-2.5 rounded-lg bg-teal-600 text-white text-sm font-semibold">
          Save Profile
        </button>
      </form>
    </div>
  );
};
