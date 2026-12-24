import React, { useEffect, useState } from "react";
import { apiRequest } from "../../api/client";
import { useAuth } from "../../context/AuthContext";

export const PatientChat: React.FC = () => {
  const { user } = useAuth();
  const [doctors, setDoctors] = useState<any[]>([]);
  const [peerId, setPeerId] = useState<number | null>(null);
  const [messages, setMessages] = useState<any[]>([]);
  const [text, setText] = useState("");
  const [err, setErr] = useState("");

  useEffect(() => {
    apiRequest<{ items: any[] }>("/api/patient/appointments")
      .then((res) => {
        const unique = new Map<number, string>();
        res.items.forEach((a) => {
          if (!["cancelled", "rejected"].includes(a.status)) {
            unique.set(a.doctor_user_id, a.doctor_name);
          }
        });
        const list = Array.from(unique.entries()).map(([uid, name]) => ({ user_id: uid, name }));
        setDoctors(list);
        if (list.length > 0) setPeerId(list[0].user_id);
      })
      .catch(() => {});
  }, []);

  const loadMsgs = (uid: number) => {
    setErr("");
    apiRequest<{ messages: any[] }>(`/api/chat/messages/${uid}`)
      .then((res) => setMessages(res.messages))
      .catch((e) => setErr(e.message));
  };

  useEffect(() => {
    if (peerId) loadMsgs(peerId);
  }, [peerId]);

  const send = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!peerId || !text.trim()) return;
    await apiRequest("/api/chat/send", {
      method: "POST",
      body: JSON.stringify({ recipient_user_id: peerId, content: text }),
    });
    setText("");
    loadMsgs(peerId);
  };

  return (
    <div className="flex flex-col h-[calc(100vh-8.5rem)] space-y-4">
      <h1 className="text-2xl font-bold text-[#102A43] shrink-0">Direct Doctor Chat</h1>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5 flex-1 min-h-0">
        <div className="hc-card p-3.5 overflow-y-auto">
          <h2 className="text-xs font-semibold text-[#627D98] uppercase tracking-wider mb-2.5 px-1">My Doctors</h2>
          {doctors.length === 0 ? (
            <p className="text-xs text-[#627D98] px-1">Book an appointment with a doctor to start direct chat.</p>
          ) : (
            <div className="space-y-1.5">
              {doctors.map((d) => (
                <button
                  key={d.user_id}
                  type="button"
                  onClick={() => setPeerId(d.user_id)}
                  className={`w-full text-left px-3 py-2.5 rounded-lg text-sm transition-colors ${
                    peerId === d.user_id ? "bg-[#0D9488] text-white font-medium" : "hover:bg-[#F5F8FC] text-[#243B53]"
                  }`}
                >
                  {d.name}
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="md:col-span-2 hc-card flex flex-col min-h-0 overflow-hidden">
          {err && <div className="p-2.5 bg-red-50 text-[#DC2626] text-xs">{err}</div>}
          <div className="flex-1 p-5 overflow-y-auto space-y-3">
            {messages.map((m) => (
              <div
                key={m.id}
                className={`max-w-[75%] p-3.5 rounded-xl text-sm ${
                  m.sender_user_id === user?.id
                    ? "ml-auto bg-[#0D9488] text-white"
                    : "bg-[#F5F8FC] border border-slate-200/80 text-[#243B53]"
                }`}
              >
                {m.content}
              </div>
            ))}
          </div>
          <form onSubmit={send} className="p-3.5 border-t border-slate-200 bg-[#F5F8FC]/60 flex gap-2.5 shrink-0">
            <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Message your doctor..." className="hc-input flex-1" />
            <button type="submit" disabled={!peerId} className="hc-btn-primary">
              Send
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
