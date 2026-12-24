import React, { useEffect, useState } from "react";
import { Star } from "lucide-react";
import { apiRequest } from "../../api/client";
import { Modal } from "../../components/Modal";
import type { DoctorDirectoryItem } from "../../types";

export const PatientDoctors: React.FC = () => {
  const [doctors, setDoctors] = useState<DoctorDirectoryItem[]>([]);
  const [search, setSearch] = useState("");
  const [specialization, setSpecialization] = useState("");
  const [location, setLocation] = useState("");
  const [maxFee, setMaxFee] = useState("");
  const [bookingDoc, setBookingDoc] = useState<DoctorDirectoryItem | null>(null);
  const [scheduledStart, setScheduledStart] = useState("");
  const [consultType, setConsultType] = useState("online");
  const [reason, setReason] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const loadDoctors = () => {
    const params = new URLSearchParams({ page_size: "50" });
    if (search) params.set("search", search);
    if (specialization) params.set("specialization", specialization);
    if (location) params.set("location", location);
    if (maxFee) params.set("max_fee", maxFee);
    apiRequest<{ items: DoctorDirectoryItem[] }>(`/api/patient/doctors?${params}`)
      .then((res) => setDoctors(res.items))
      .catch(() => {});
  };

  useEffect(() => {
    loadDoctors();
  }, []);

  const handleBook = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!bookingDoc) return;
    setErr("");
    setMsg("");
    try {
      await apiRequest("/api/patient/appointments", {
        method: "POST",
        body: JSON.stringify({
          doctor_id: bookingDoc.doctor_id,
          scheduled_start: scheduledStart,
          duration_minutes: 30,
          consultation_type: consultType,
          reason,
        }),
      });
      setBookingDoc(null);
      setMsg("Appointment requested! Go to Appointments & Pay to complete payment.");
    } catch (error: any) {
      setErr(error.message);
    }
  };

  return (
    <div className="space-y-5">
      <h1 className="text-2xl font-bold text-slate-900">Find Verified Doctors</h1>
      {msg && <div className="p-3 bg-emerald-50 text-emerald-700 rounded-lg text-sm border border-emerald-200">{msg}</div>}
      {err && <div className="p-3 bg-rose-50 text-rose-700 rounded-lg text-sm border border-rose-200">{err}</div>}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 bg-white p-4 rounded-xl border border-slate-200">
        <input placeholder="Name or condition..." value={search} onChange={(e) => setSearch(e.target.value)} className="px-3 py-2 border rounded-lg text-sm" />
        <input placeholder="Specialization" value={specialization} onChange={(e) => setSpecialization(e.target.value)} className="px-3 py-2 border rounded-lg text-sm" />
        <input placeholder="Location" value={location} onChange={(e) => setLocation(e.target.value)} className="px-3 py-2 border rounded-lg text-sm" />
        <input type="number" placeholder="Max Fee (INR)" value={maxFee} onChange={(e) => setMaxFee(e.target.value)} className="px-3 py-2 border rounded-lg text-sm" />
        <button type="button" onClick={loadDoctors} className="px-4 py-2 rounded-lg bg-teal-600 text-white text-sm font-semibold">
          Search
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {doctors.map((d) => (
          <div key={d.doctor_id} className="bg-white p-5 rounded-xl border border-slate-200 space-y-3">
            <div className="flex justify-between items-start">
              <div>
                <h2 className="font-bold text-slate-900 text-lg">{d.full_name}</h2>
                <p className="text-sm text-teal-700 font-medium">{d.specialization}</p>
                <p className="text-xs text-slate-500">{d.qualifications} • {d.experience_years} yrs exp • {d.location || "Remote"}</p>
              </div>
              <div className="text-right">
                <p className="font-bold text-slate-900">₹{d.consultation_fee}</p>
                <p className="text-xs text-amber-600 flex items-center justify-end gap-1">
                  <Star className="w-3.5 h-3.5 fill-amber-500" /> {d.average_rating.toFixed(1)} ({d.total_reviews})
                </p>
              </div>
            </div>
            {d.conditions_treated && (
              <p className="text-xs text-slate-600"><strong>Conditions:</strong> {d.conditions_treated}</p>
            )}
            <button
              type="button"
              onClick={() => { setBookingDoc(d); setScheduledStart(""); setReason(""); }}
              className="w-full py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-sm font-semibold"
            >
              Book Appointment
            </button>
          </div>
        ))}
      </div>

      <Modal open={!!bookingDoc} title={`Book with ${bookingDoc?.full_name || ""}`} onClose={() => setBookingDoc(null)}>
        <form onSubmit={handleBook} className="space-y-3">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Date & Time *</label>
            <input type="datetime-local" required value={scheduledStart} onChange={(e) => setScheduledStart(e.target.value)} className="w-full px-3 py-2 border rounded-lg text-sm" />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Consultation Type</label>
            <select value={consultType} onChange={(e) => setConsultType(e.target.value)} className="w-full px-3 py-2 border rounded-lg text-sm bg-white">
              <option value="online">Online Video / Chat Consultation</option>
              <option value="offline">In-Clinic (Offline) Consultation</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Reason for Visit</label>
            <textarea value={reason} onChange={(e) => setReason(e.target.value)} className="w-full px-3 py-2 border rounded-lg text-sm" />
          </div>
          <button type="submit" className="w-full py-2.5 rounded-lg bg-teal-600 text-white font-semibold text-sm">
            Request Appointment (₹{bookingDoc?.consultation_fee})
          </button>
        </form>
      </Modal>
    </div>
  );
};
