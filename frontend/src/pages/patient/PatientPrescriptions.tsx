import React, { useEffect, useState } from "react";
import { Download, Printer } from "lucide-react";
import { apiRequest, downloadProtectedFile } from "../../api/client";

export const PatientPrescriptions: React.FC = () => {
  const [items, setItems] = useState<any[]>([]);

  useEffect(() => {
    apiRequest<{ items: any[] }>("/api/prescriptions/my")
      .then((r) => setItems(r.items))
      .catch(() => {});
  }, []);

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-900">My Prescriptions</h1>
        <button
          type="button"
          onClick={() => window.print()}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 text-xs font-medium"
        >
          <Printer className="w-4 h-4" /> Print Page
        </button>
      </div>

      {items.length === 0 ? (
        <div className="bg-white p-6 rounded-xl border border-slate-200 text-sm text-slate-500">
          No prescriptions issued yet.
        </div>
      ) : (
        <div className="space-y-4">
          {items.map((rx) => (
            <div key={rx.id} className="bg-white p-5 rounded-xl border border-slate-200 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="font-bold text-slate-900">Prescription #{rx.id} — {rx.doctor_name}</h2>
                  <p className="text-xs text-slate-500">{rx.doctor_specialization} • Issued {new Date(rx.issued_at).toLocaleString()}</p>
                </div>
                <button
                  type="button"
                  onClick={() => downloadProtectedFile(`/api/prescriptions/${rx.id}/download`, `prescription_${rx.id}.html`)}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 text-white text-xs font-medium"
                >
                  <Download className="w-4 h-4" /> Download
                </button>
              </div>
              <p className="text-sm text-slate-700"><strong>Assessment:</strong> {rx.diagnosis_summary}</p>
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left border border-slate-200">
                  <thead className="bg-slate-50">
                    <tr>
                      <th className="p-2 border-b">Medication</th>
                      <th className="p-2 border-b">Dosage</th>
                      <th className="p-2 border-b">Frequency</th>
                      <th className="p-2 border-b">Duration</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rx.medications?.map((m: any, i: number) => (
                      <tr key={i} className="border-b">
                        <td className="p-2 font-medium">{m.name}</td>
                        <td className="p-2">{m.dosage}</td>
                        <td className="p-2">{m.frequency}</td>
                        <td className="p-2">{m.duration}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {rx.instructions && <p className="text-xs text-slate-600"><strong>Instructions:</strong> {rx.instructions}</p>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
