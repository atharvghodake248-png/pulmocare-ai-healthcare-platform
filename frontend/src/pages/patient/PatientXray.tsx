import React, { useEffect, useState } from "react";
import { Download, UploadCloud } from "lucide-react";
import { apiRequest, downloadProtectedFile } from "../../api/client";
import { StatusBadge } from "../../components/StatusBadge";
import type { XrayAnalysisItem } from "../../types";

export const PatientXray: React.FC = () => {
  const [analyses, setAnalyses] = useState<XrayAnalysisItem[]>([]);
  const [modelStatus, setModelStatus] = useState<any>(null);
  const [modelChoice, setModelChoice] = useState<"convnextv2" | "densenet121">("convnextv2");
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [err, setErr] = useState("");
  const [selected, setSelected] = useState<XrayAnalysisItem | null>(null);

  const load = () => {
    apiRequest<{ items: XrayAnalysisItem[] }>("/api/xray/my-analyses")
      .then((res) => {
        setAnalyses(res.items);
        if (res.items.length > 0 && !selected) setSelected(res.items[0]);
      })
      .catch(() => {});
    apiRequest("/api/xray/model-status").then(setModelStatus).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setErr("");
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("model_choice", modelChoice);
      const res = await apiRequest<XrayAnalysisItem>("/api/xray/analyze", {
        method: "POST",
        body: fd,
      });
      setSelected(res);
      setFile(null);
      load();
    } catch (error: any) {
      setErr(error.message || "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const topFivePredictions = selected?.predictions
    ? Object.entries(selected.predictions)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 5)
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#102A43]">Chest X-Ray AI Analysis</h1>
        <p className="text-sm text-[#627D98] mt-1">
          Upload a chest radiograph (JPG, JPEG, PNG) to view the top 5 preliminary findings.
        </p>
      </div>

      {modelStatus && !modelStatus.model_exists && (
        <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-sm text-[#D97706]">
          <strong>Model Status:</strong>{" "}
          {modelStatus.configured
            ? `Configured path (${modelStatus.model_path}) not found yet.`
            : modelStatus.message}
        </div>
      )}

      <form onSubmit={handleUpload} className="hc-card p-5 space-y-3">
        <div className="flex flex-wrap items-center gap-4">
          <label className="flex items-center gap-2.5 px-4 py-2.5 rounded-lg border border-dashed border-[#0D9488] bg-[#F0FDFA] text-[#0D9488] text-sm font-medium cursor-pointer hover:bg-teal-100/50 transition-colors">
            <UploadCloud className="w-5 h-5" />
            <span>{file ? file.name : "Choose Chest X-Ray (JPG, JPEG, PNG)"}</span>
            <input
              type="file"
              accept=".jpg,.jpeg,.png,image/jpeg,image/png"
              className="hidden"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
            />
          </label>
          <select
            aria-label="Select AI Model"
            value={modelChoice}
            onChange={(e) => setModelChoice(e.target.value as "convnextv2" | "densenet121")}
            className="hc-input w-auto min-w-[230px]"
          >
            <option value="convnextv2">ConvNeXtV2-Tiny (15 classes)</option>
            <option value="densenet121">DenseNet121 (14 classes)</option>
          </select>
          <button
            type="submit"
            disabled={!file || uploading}
            className="hc-btn-primary"
          >
            {uploading ? "Uploading & Analyzing..." : "Upload & Run AI Analysis"}
          </button>
        </div>
        {err && <p className="text-sm text-[#DC2626]">{err}</p>}
      </form>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="hc-card p-4 space-y-2.5">
          <h2 className="font-semibold text-[#102A43] text-sm mb-2">Previous Uploads</h2>
          {analyses.length === 0 ? (
            <p className="text-sm text-[#627D98]">No X-rays uploaded yet.</p>
          ) : (
            analyses.map((a) => (
              <button
                key={a.id}
                type="button"
                onClick={() => setSelected(a)}
                className={`w-full text-left p-3 rounded-lg border text-sm transition-colors ${
                  selected?.id === a.id
                    ? "border-[#0D9488] bg-[#F0FDFA]"
                    : "border-slate-200 hover:bg-slate-50"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-medium text-[#243B53] truncate">{a.original_filename}</span>
                  <StatusBadge status={a.analysis_status} />
                </div>
                <p className="text-xs text-[#627D98] mt-1">
                  {a.top_finding ? `Top Finding: ${a.top_finding}` : a.model_version}
                </p>
              </button>
            ))
          )}
        </div>

        <div className="lg:col-span-2 hc-card p-6">
          {!selected ? (
            <p className="text-sm text-[#627D98]">Select an upload to view results.</p>
          ) : (
            <div className="space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-200">
                <div>
                  <h2 className="text-lg font-bold text-[#102A43]">
                    Analysis #{selected.id} — Top 5 Findings
                  </h2>
                  <p className="text-xs text-[#627D98] mt-0.5">
                    Model: {selected.model_name} ({selected.model_version}) • AI trained model prediction.
                  </p>
                </div>
                {selected.analysis_status === "completed" && (
                  <button
                    type="button"
                    onClick={() =>
                      downloadProtectedFile(`/api/xray/${selected.id}/report`, `xray_report_${selected.id}.html`)
                    }
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-[#102A43] hover:bg-[#1E3A5F] text-white text-xs font-semibold transition-colors"
                  >
                    <Download className="w-4 h-4" />
                    Download Report
                  </button>
                )}
              </div>

              {selected.error_message && (
                <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-[#D97706] text-sm">
                  {selected.error_message}
                </div>
              )}

              {topFivePredictions.length > 0 && (
                <div className="space-y-3.5">
                  {topFivePredictions.map(([label, score], idx) => (
                    <div key={label} className="space-y-1.5">
                      <div className="flex justify-between text-sm font-medium text-[#243B53]">
                        <span className="flex items-center gap-2">
                          <span className="w-5 h-5 rounded-full bg-[#F5F8FC] border border-slate-200 text-[11px] font-bold text-[#102A43] flex items-center justify-center">
                            {idx + 1}
                          </span>
                          {label}
                        </span>
                        <span className="font-semibold text-[#102A43]">
                          {(score * 100).toFixed(1)}%
                        </span>
                      </div>
                      <div className="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden">
                        <div
                          className={`h-full rounded-full transition-all ${
                            idx === 0 ? "bg-[#0D9488]" : "bg-[#102A43]/70"
                          }`}
                          style={{ width: `${Math.min(100, Math.max(2, score * 100))}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
