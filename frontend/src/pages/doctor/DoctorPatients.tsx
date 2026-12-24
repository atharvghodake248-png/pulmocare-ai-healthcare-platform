import React, { useEffect, useState } from "react";
import { apiRequest, getToken } from "../../api/client";
import { Modal } from "../../components/Modal";
import { StatusBadge } from "../../components/StatusBadge";

const AuthorizedXrayImage: React.FC<{
  analysisId: number;
  alt: string;
  onExpand: (url: string) => void;
}> = ({ analysisId, alt, onExpand }) => {
  const [imgUrl, setImgUrl] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let objectUrl: string | null = null;
    const token = getToken();
    fetch(`/api/xray/${analysisId}/image`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
      .then((res) => {
        if (!res.ok) throw new Error("Failed to load image");
        return res.blob();
      })
      .then((blob) => {
        objectUrl = URL.createObjectURL(blob);
        setImgUrl(objectUrl);
      })
      .catch(() => setFailed(true));

    return () => {
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [analysisId]);

  if (failed) {
    return (
      <div className="w-40 h-40 rounded-lg bg-slate-100 border border-slate-200 flex items-center justify-center text-xs text-[#627D98]">
        Image unavailable
      </div>
    );
  }
  if (!imgUrl) {
    return (
      <div className="w-40 h-40 rounded-lg bg-slate-100 border border-slate-200 flex items-center justify-center text-xs text-[#627D98]">
        Loading X-ray...
      </div>
    );
  }
  return (
    <button
      type="button"
      onClick={() => onExpand(imgUrl)}
      className="group relative w-40 h-40 rounded-lg overflow-hidden border border-slate-300 bg-black shrink-0"
      title="Click to enlarge X-ray"
    >
      <img src={imgUrl} alt={alt} className="w-full h-full object-contain" />
      <span className="absolute bottom-1 right-1 px-1.5 py-0.5 rounded bg-black/70 text-white text-[10px] opacity-0 group-hover:opacity-100 transition-opacity">
        Zoom
      </span>
    </button>
  );
};

export const DoctorPatients: React.FC = () => {
  const [patients, setPatients] = useState<any[]>([]);
  const [selectedPatient, setSelectedPatient] = useState<any | null>(null);
  const [xrays, setXrays] = useState<any[]>([]);
  const [zoomImgUrl, setZoomImgUrl] = useState<string | null>(null);
  const [rxOpen, setRxOpen] = useState(false);
  const [diagnosis, setDiagnosis] = useState("");
  const [medName, setMedName] = useState("");
  const [dosage, setDosage] = useState("");
  const [frequency, setFrequency] = useState("");
  const [duration, setDuration] = useState("");
  const [instructions, setInstructions] = useState("");
  const [msg, setMsg] = useState("");

  useEffect(() => {
    apiRequest<{ items: any[] }>("/api/doctor/patients")
      .then((res) => setPatients(res.items))
      .catch(() => {});
  }, []);

  const viewXrays = async (p: any) => {
    setSelectedPatient(p);
    setRxOpen(false);
    const res = await apiRequest<{ items: any[] }>(`/api/doctor/patients/${p.patient_id}/xrays`);
    setXrays(res.items);
  };

  const issuePrescription = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedPatient) return;
    await apiRequest("/api/prescriptions", {
      method: "POST",
      body: JSON.stringify({
        patient_id: selectedPatient.patient_id,
        diagnosis_summary: diagnosis,
        medications: [{ name: medName, dosage, frequency, duration }],
        instructions,
      }),
    });
    setRxOpen(false);
    setMsg(`Prescription issued for ${selectedPatient.full_name}.`);
    setDiagnosis(""); setMedName(""); setDosage(""); setFrequency(""); setDuration(""); setInstructions("");
  };

  return (
    <div className="space-y-5">
      <h1 className="text-2xl font-bold text-[#102A43]">Assigned Patients, X-Ray Reports & Prescriptions</h1>
      {msg && <div className="p-3 bg-green-50 text-[#16A34A] rounded-lg text-sm border border-green-200">{msg}</div>}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {patients.map((p) => (
          <div key={p.patient_id} className="hc-card p-5 space-y-2">
            <h3 className="font-semibold text-[#102A43]">{p.full_name}</h3>
            <p className="text-xs text-[#627D98]">{p.email} • {p.phone || "No phone"}</p>
            <p className="text-xs text-[#243B53]">Blood Group: {p.blood_group || "N/A"} • Allergies: {p.allergies || "None"}</p>
            <p className="text-xs text-[#243B53]">History: {p.medical_history_notes || "No notes"}</p>
            <div className="pt-2 flex gap-2">
              <button type="button" onClick={() => viewXrays(p)} className="hc-btn-secondary px-3 py-1.5 text-xs">
                View X-Ray Reports
              </button>
              <button type="button" onClick={() => { setSelectedPatient(p); setRxOpen(true); }} className="hc-btn-primary px-3 py-1.5 text-xs">
                Issue Prescription
              </button>
            </div>
          </div>
        ))}
      </div>

      {selectedPatient && !rxOpen && (
        <div className="hc-card p-5 space-y-4">
          <h2 className="font-semibold text-[#102A43]">
            Authorized X-Ray Images & Analyses for {selectedPatient.full_name}
          </h2>
          {xrays.length === 0 ? (
            <p className="text-sm text-[#627D98]">No X-ray uploads found for this patient.</p>
          ) : (
            <div className="space-y-4">
              {xrays.map((x) => {
                const topFive = x.predictions
                  ? Object.entries(x.predictions as Record<string, number>)
                      .sort((a, b) => b[1] - a[1])
                      .slice(0, 5)
                  : [];
                return (
                  <div key={x.id} className="p-4 rounded-xl bg-[#F5F8FC] border border-slate-200 flex flex-col sm:flex-row gap-4">
                    <AuthorizedXrayImage
                      analysisId={x.id}
                      alt={x.original_filename || `X-ray #${x.id}`}
                      onExpand={(url) => setZoomImgUrl(url)}
                    />
                    <div className="flex-1 space-y-2">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <p className="font-semibold text-[#102A43] text-sm">
                          Analysis #{x.id} — {x.original_filename || "Chest X-Ray"}
                        </p>
                        <StatusBadge status={x.analysis_status} />
                      </div>
                      <p className="text-xs text-[#627D98]">
                        Model: {x.model_name} ({x.model_version}) • AI trained model prediction.
                      </p>
                      {topFive.length > 0 && (
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-1.5 pt-1">
                          {topFive.map(([label, score]) => (
                            <div key={label} className="flex justify-between text-xs text-[#243B53]">
                              <span>{label}</span>
                              <span className="font-semibold text-[#102A43]">{(score * 100).toFixed(1)}%</span>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      <Modal open={!!zoomImgUrl} title="Patient Chest X-Ray Image" onClose={() => setZoomImgUrl(null)}>
        {zoomImgUrl && (
          <div className="bg-black rounded-lg overflow-hidden">
            <img src={zoomImgUrl} alt="Enlarged chest X-ray" className="w-full max-h-[70vh] object-contain" />
          </div>
        )}
      </Modal>

      <Modal open={rxOpen} title={`Issue Prescription for ${selectedPatient?.full_name || ""}`} onClose={() => setRxOpen(false)}>
        <form onSubmit={issuePrescription} className="space-y-3">
          <textarea required placeholder="Diagnosis / Clinical Assessment" value={diagnosis} onChange={(e) => setDiagnosis(e.target.value)} className="hc-input" />
          <input required placeholder="Medication Name" value={medName} onChange={(e) => setMedName(e.target.value)} className="hc-input" />
          <div className="grid grid-cols-3 gap-2">
            <input required placeholder="Dosage (e.g. 500mg)" value={dosage} onChange={(e) => setDosage(e.target.value)} className="hc-input" />
            <input required placeholder="Frequency (e.g. BID)" value={frequency} onChange={(e) => setFrequency(e.target.value)} className="hc-input" />
            <input required placeholder="Duration (e.g. 5 days)" value={duration} onChange={(e) => setDuration(e.target.value)} className="hc-input" />
          </div>
          <textarea placeholder="Instructions" value={instructions} onChange={(e) => setInstructions(e.target.value)} className="hc-input" />
          <button type="submit" className="hc-btn-primary w-full">
            Issue & Generate Prescription
          </button>
        </form>
      </Modal>
    </div>
  );
};
