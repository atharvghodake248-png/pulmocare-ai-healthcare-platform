import React, { useEffect, useRef, useState } from "react";
import { AlertTriangle, Plus, Send } from "lucide-react";
import { apiRequest } from "../../api/client";
import { MarkdownText } from "../../components/MarkdownText";

export const PatientChatbot: React.FC = () => {
  const [conversations, setConversations] = useState<any[]>([]);
  const [activeId, setActiveId] = useState<number | null>(null);
  const [messages, setMessages] = useState<any[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const loadConversations = () => {
    apiRequest<{ items: any[] }>("/api/chatbot/conversations")
      .then((res) => setConversations(res.items))
      .catch(() => {});
  };

  useEffect(() => {
    loadConversations();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const openConversation = async (id: number) => {
    setActiveId(id);
    const res = await apiRequest<{ messages: any[] }>(`/api/chatbot/conversations/${id}/messages`);
    setMessages(res.messages);
  };

  const startNew = () => {
    setActiveId(null);
    setMessages([]);
  };

  const sendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || sending) return;
    const text = input.trim();
    setInput("");
    setMessages((prev) => [...prev, { id: Date.now(), sender_role: "patient", content: text }]);
    setSending(true);
    try {
      const res = await apiRequest<{
        conversation_id: number;
        reply: string;
        is_urgent_flagged: boolean;
      }>("/api/chatbot/message", {
        method: "POST",
        body: JSON.stringify({ conversation_id: activeId, message: text }),
      });
      setActiveId(res.conversation_id);
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now() + 1,
          sender_role: "assistant",
          content: res.reply,
          is_urgent_flagged: res.is_urgent_flagged,
        },
      ]);
      loadConversations();
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="flex flex-col h-[calc(100vh-8.5rem)] space-y-4">
      <div className="flex items-center justify-between shrink-0">
        <div>
          <h1 className="text-2xl font-bold text-[#102A43]">AI Health Assistant</h1>
          <p className="text-xs text-[#627D98] mt-0.5">
            General health & wellness guidance — consult a clinician for personal medical decisions.
          </p>
        </div>
        <button type="button" onClick={startNew} className="hc-btn-primary">
          <Plus className="w-4 h-4" /> New Chat
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-5 flex-1 min-h-0">
        <div className="hc-card p-3.5 flex flex-col min-h-0">
          <p className="text-xs font-semibold text-[#627D98] uppercase tracking-wider mb-2.5 px-1">
            Previous Conversations
          </p>
          <div className="flex-1 overflow-y-auto space-y-1.5 pr-1">
            {conversations.length === 0 ? (
              <p className="text-xs text-[#627D98] px-1">No previous chats yet.</p>
            ) : (
              conversations.map((c) => (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => openConversation(c.id)}
                  className={`w-full text-left px-3 py-2.5 rounded-lg text-sm truncate transition-colors ${
                    activeId === c.id
                      ? "bg-[#0D9488] text-white font-medium shadow-sm"
                      : "hover:bg-[#F5F8FC] text-[#243B53]"
                  }`}
                >
                  {c.title}
                </button>
              ))
            )}
          </div>
        </div>

        <div className="md:col-span-2 hc-card flex flex-col min-h-0 overflow-hidden">
          <div className="flex-1 p-5 overflow-y-auto space-y-4 bg-white">
            {messages.length === 0 && (
              <div className="h-full flex flex-col items-center justify-center text-center text-[#627D98] px-4">
                <p className="text-base font-semibold text-[#102A43]">Ask a general health question</p>
                <p className="text-xs mt-1 max-w-md">
                  Get clear, structured wellness information. Urgent symptoms are automatically flagged.
                </p>
              </div>
            )}
            {messages.map((m) => (
              <div
                key={m.id}
                className={`max-w-[85%] p-4 rounded-xl ${
                  m.sender_role === "patient"
                    ? "ml-auto bg-[#0D9488] text-white text-sm"
                    : m.is_urgent_flagged
                    ? "bg-red-50 border border-[#F97360] text-[#243B53]"
                    : "bg-[#F5F8FC] border border-slate-200/80 text-[#243B53]"
                }`}
              >
                {m.is_urgent_flagged && (
                  <div className="flex items-center gap-1.5 font-bold text-[#DC2626] text-xs uppercase tracking-wide mb-1.5">
                    <AlertTriangle className="w-4 h-4 text-[#F97360]" /> Urgent Care Recommended
                  </div>
                )}
                {m.sender_role === "patient" ? (
                  <p className="whitespace-pre-wrap">{m.content}</p>
                ) : (
                  <MarkdownText content={m.content} />
                )}
              </div>
            ))}
            <div ref={bottomRef} />
          </div>

          <form onSubmit={sendMessage} className="p-3.5 border-t border-slate-200 bg-[#F5F8FC]/60 flex gap-2.5 shrink-0">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a general health question..."
              className="hc-input flex-1"
            />
            <button type="submit" disabled={sending} className="hc-btn-primary">
              <Send className="w-4 h-4" />
              {sending ? "..." : "Send"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
