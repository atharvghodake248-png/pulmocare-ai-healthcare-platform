import React, { useEffect, useState } from "react";
import { Plus, Search } from "lucide-react";
import { apiRequest } from "../../api/client";
import { StatusBadge } from "../../components/StatusBadge";
import { Modal } from "../../components/Modal";
import { Pagination } from "../../components/Pagination";

export const AdminDoctors: React.FC = () => {
  const [items, setItems] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [createOpen, setCreateOpen] = useState(false);

  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    phone: "",
    qualifications: "",
    university: "",
    graduation_year: 2018,
    experience_years: 5,
    specialization: "Pulmonology",
    conditions_treated: "",
    location: "",
    consultation_fee: 700,
    verify_immediately: true,
  });

  const loadDoctors = () => {
    const params = new URLSearchParams({ page: String(page), page_size: "50" });
    if (search) params.set("search", search);
    if (statusFilter) params.set("verification_status", statusFilter);
    apiRequest<{ items: any[]; total: number }>(`/api/admin/doctors?${params}`)
      .then((res) => {
        setItems(res.items);
        setTotal(res.total);
      })
      .catch((e) => setErr(e.message));
  };

  useEffect(() => {
    loadDoctors();
  }, [page, statusFilter]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    setMsg("");
    try {
      await apiRequest("/api/admin/doctors", {
        method: "POST",
        body: JSON.stringify(form),
      });
      setCreateOpen(false);
      setMsg("Doctor account created.");
      loadDoctors();
    } catch (error: any) {
      setErr(error.message);
    }
  };

  const handleVerifyOrToggle = async (doctorId: number, updates: any) => {
    setErr("");
    setMsg("");
    try {
      await apiRequest(`/api/admin/doctors/${doctorId}`, {
        method: "PUT",
        body: JSON.stringify(updates),
      });
      setMsg("Doctor updated.");
      loadDoctors();
    } catch (error: any) {
      setErr(error.message);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold text-slate-900">Doctor Management & Verification</h1>
        <button
          type="button"
          onClick={() => setCreateOpen(true)}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-teal-600 text-white text-sm font-semibold hover:bg-teal-700"
        >
          <Plus className="w-4 h-4" />
          Add Doctor
        </button>
      </div>

      {msg && <div className="p-3 rounded-lg bg-emerald-50 text-emerald-700 text-sm border border-emerald-200">{msg}</div>}
      {err && <div className="p-3 rounded-lg bg-rose-50 text-rose-700 text-sm border border-rose-200">{err}</div>}

      <div className="flex flex-wrap gap-3 bg-white p-4 rounded-xl border border-slate-200">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            placeholder="Search by name, email, specialization..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && loadDoctors()}
            className="w-full pl-9 pr-3 py-2 rounded-lg border border-slate-300 text-sm"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}
          className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
        >
          <option value="">All Verification Statuses</option>
          <option value="pending">Pending</option>
          <option value="verified">Verified</option>
          <option value="rejected">Rejected</option>
        </select>
        <button
          type="button"
          onClick={() => { setPage(1); loadDoctors(); }}
          className="px-4 py-2 rounded-lg bg-slate-800 text-white text-sm font-medium"
        >
          Filter
        </button>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
            <tr>
              <th className="px-4 py-3">Doctor</th>
              <th className="px-4 py-3">Credentials</th>
              <th className="px-4 py-3">Specialization & Fee</th>
              <th className="px-4 py-3">Verification</th>
              <th className="px-4 py-3">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {items.map((d) => (
              <tr key={d.doctor_id}>
                <td className="px-4 py-3">
                  <p className="font-semibold text-slate-900">{d.full_name}</p>
                  <p className="text-xs text-slate-500">{d.email}</p>
                </td>
                <td className="px-4 py-3 text-xs text-slate-600">
                  <p>{d.qualifications}</p>
                  <p>{d.university} ({d.graduation_year}) • {d.experience_years} yrs</p>
                </td>
                <td className="px-4 py-3">
                  <p className="font-medium text-slate-800">{d.specialization}</p>
                  <p className="text-xs text-slate-500">₹{d.consultation_fee} • {d.location || "N/A"}</p>
                </td>
                <td className="px-4 py-3 space-y-1">
                  <StatusBadge status={d.verification_status} />
                  <p className="text-xs text-slate-500">{d.is_active ? "Active" : "Inactive"}</p>
                </td>
                <td className="px-4 py-3 space-x-2">
                  {d.verification_status !== "verified" && (
                    <button
                      type="button"
                      onClick={() => handleVerifyOrToggle(d.doctor_id, { verification_status: "verified" })}
                      className="px-2.5 py-1 rounded bg-emerald-600 text-white text-xs font-medium"
                    >
                      Verify & Activate
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => handleVerifyOrToggle(d.doctor_id, { is_active: !d.is_active })}
                    className="px-2.5 py-1 rounded border border-slate-300 text-xs font-medium"
                  >
                    {d.is_active ? "Deactivate" : "Activate"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="px-4 pb-4">
          <Pagination page={page} pageSize={10} total={total} onPageChange={setPage} />
        </div>
      </div>

      <Modal open={createOpen} title="Add & Onboard Doctor" onClose={() => setCreateOpen(false)}>
        <form onSubmit={handleCreate} className="space-y-3">
          <input required placeholder="Full Name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
          <input required type="email" placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
          <input required type="password" minLength={8} placeholder="Temporary Password (min 8 chars)" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
          <input required placeholder="Qualifications (e.g. MBBS, MD)" value={form.qualifications} onChange={(e) => setForm({ ...form, qualifications: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
          <input required placeholder="University" value={form.university} onChange={(e) => setForm({ ...form, university: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
          <div className="grid grid-cols-2 gap-3">
            <input required type="number" placeholder="Graduation Year" value={form.graduation_year} onChange={(e) => setForm({ ...form, graduation_year: Number(e.target.value) })} className="w-full px-3 py-2 border rounded-lg text-sm" />
            <input required type="number" placeholder="Experience (Years)" value={form.experience_years} onChange={(e) => setForm({ ...form, experience_years: Number(e.target.value) })} className="w-full px-3 py-2 border rounded-lg text-sm" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <input required placeholder="Specialization" value={form.specialization} onChange={(e) => setForm({ ...form, specialization: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
            <input required type="number" placeholder="Fee (INR)" value={form.consultation_fee} onChange={(e) => setForm({ ...form, consultation_fee: Number(e.target.value) })} className="w-full px-3 py-2 border rounded-lg text-sm" />
          </div>
          <input placeholder="Location / City" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input type="checkbox" checked={form.verify_immediately} onChange={(e) => setForm({ ...form, verify_immediately: e.target.checked })} />
            Verify credentials and activate immediately
          </label>
          <button type="submit" className="w-full py-2.5 rounded-lg bg-teal-600 text-white font-semibold text-sm">
            Create Doctor Profile
          </button>
        </form>
      </Modal>
    </div>
  );
};
