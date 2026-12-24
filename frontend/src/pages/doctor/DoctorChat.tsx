import React, { useEffect, useState } from "react";
import { apiRequest } from "../../api/client";
import { useAuth } from "../../context/AuthContext";

export const DoctorChat: React.FC = () => {
  const { user } = useAuth();
  const [patients, setPatients] = useState<any[]>([]);
  const [peerId, setPeerId] = useState<number | null>(null);
  const [messages, setMessages] = useState<any[]>([]);
  const [text, setText] = useState("");

  useEffect(() => {
    apiRequest<{ items: any[] }>("/api/doctor/patients")
      .then((res) => {
        setPatients(res.items);
        if (res.items.length > 0) setPeerId(res.items[0].user_id);
      })
      .catch(() => {});
  }, []);

  const loadMsgs = (uid: number) => {
    apiRequest<{ messages: any[] }>(`/api/chat/messages/${uid}`)
      .then((res) => setMessages(res.messages))
      .catch(() => {});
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
      <h1 className="text-2xl font-bold text-[#102A43] shrink-0">Authorized Patient Chat</h1>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5 flex-1 min-h-0">
        <div className="hc-card p-3.5 overflow-y-auto">
          <h2 className="text-xs font-semibold text-[#627D98] uppercase tracking-wider mb-2.5 px-1">Authorized Patients</h2>
          <div className="space-y-1.5">
            {patients.map((p) => (
              <button
                key={p.user_id}
                type="button"
                onClick={() => setPeerId(p.user_id)}
                className={`w-full text-left px-3 py-2.5 rounded-lg text-sm transition-colors ${
                  peerId === p.user_id ? "bg-[#0D9488] text-white font-medium" : "hover:bg-[#F5F8FC] text-[#243B53]"
                }`}
              >
                {p.full_name}
              </button>
            ))}
          </div>
        </div>

        <div className="md:col-span-2 hc-card flex flex-col min-h-0 overflow-hidden">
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
                <p>{m.content}</p>
              </div>
            ))}
          </div>
          <form onSubmit={send} className="p-3.5 border-t border-slate-200 bg-[#F5F8FC]/60 flex gap-2.5 shrink-0">
            <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Write a message to your patient..." className="hc-input flex-1" />
            <button type="submit" disabled={!peerId} className="hc-btn-primary">
              Send
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
