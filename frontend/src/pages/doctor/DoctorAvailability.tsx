import React, { useEffect, useState } from "react";
import { apiRequest } from "../../api/client";

const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

export const DoctorAvailability: React.FC = () => {
  const [fee, setFee] = useState(800);
  const [bio, setBio] = useState("");
  const [conditions, setConditions] = useState("");
  const [slots, setSlots] = useState<any[]>([]);
  const [msg, setMsg] = useState("");

  useEffect(() => {
    apiRequest<any>("/api/doctor/availability").then((res) => {
      setFee(res.consultation_fee);
      setBio(res.bio || "");
      setConditions(res.conditions_treated || "");
      setSlots(res.slots || []);
    });
  }, []);

  const addSlot = () => {
    setSlots([...slots, { day_of_week: 0, start_time: "09:00", end_time: "13:00", slot_duration_minutes: 30, is_available: true }]);
  };

  const saveAll = async () => {
    setMsg("");
    await apiRequest("/api/doctor/profile-settings", {
      method: "PUT",
      body: JSON.stringify({ consultation_fee: Number(fee), bio, conditions_treated: conditions }),
    });
    await apiRequest("/api/doctor/availability", {
      method: "PUT",
      body: JSON.stringify(slots),
    });
    setMsg("Availability and consultation settings saved.");
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <h1 className="text-2xl font-bold text-slate-900">Availability & Consultation Settings</h1>
      {msg && <div className="p-3 bg-emerald-50 text-emerald-700 rounded-lg text-sm border border-emerald-200">{msg}</div>}

      <div className="bg-white p-5 rounded-xl border border-slate-200 space-y-4">
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Consultation Fee (INR)</label>
          <input type="number" value={fee} onChange={(e) => setFee(Number(e.target.value))} className="w-48 px-3 py-2 border rounded-lg text-sm" />
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Conditions Treated</label>
          <input type="text" value={conditions} onChange={(e) => setConditions(e.target.value)} className="w-full px-3 py-2 border rounded-lg text-sm" />
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Bio</label>
          <textarea rows={3} value={bio} onChange={(e) => setBio(e.target.value)} className="w-full px-3 py-2 border rounded-lg text-sm" />
        </div>
      </div>

      <div className="bg-white p-5 rounded-xl border border-slate-200 space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="font-semibold text-slate-900">Weekly Working Hours</h2>
          <button type="button" onClick={addSlot} className="px-3 py-1.5 rounded-lg border border-slate-300 text-xs font-medium">
            + Add Window
          </button>
        </div>
        {slots.map((s, i) => (
          <div key={i} className="flex flex-wrap items-center gap-2 p-2 bg-slate-50 rounded-lg border border-slate-200">
            <select value={s.day_of_week} onChange={(e) => { const next = [...slots]; next[i].day_of_week = Number(e.target.value); setSlots(next); }} className="px-2 py-1.5 border rounded text-sm bg-white">
              {DAYS.map((d, idx) => <option key={d} value={idx}>{d}</option>)}
            </select>
            <input type="time" value={s.start_time} onChange={(e) => { const next = [...slots]; next[i].start_time = e.target.value; setSlots(next); }} className="px-2 py-1.5 border rounded text-sm" />
            <span>to</span>
            <input type="time" value={s.end_time} onChange={(e) => { const next = [...slots]; next[i].end_time = e.target.value; setSlots(next); }} className="px-2 py-1.5 border rounded text-sm" />
            <button type="button" onClick={() => setSlots(slots.filter((_, idx) => idx !== i))} className="text-xs text-rose-600 ml-auto">Remove</button>
          </div>
        ))}
        <button type="button" onClick={saveAll} className="px-5 py-2.5 rounded-lg bg-teal-600 text-white text-sm font-semibold">
          Save Settings
        </button>
      </div>
    </div>
  );
};
