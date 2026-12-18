import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Send, Sparkles } from "lucide-react";
import { apiRequest } from "../api/client";
import { AmmuAvatar } from "../components/Brand";
import type { AIConversation, AIMessage } from "../types";

const QUICK_PROMPTS = [
  "Hey Ammu, what should I cook today?",
  "Ammu, what ingredients do we have?",
  "Which ingredients will expire soon?",
  "Can I prepare dinner under ₹100?",
  "What should I purchase this week?",
  "How much protein does my top meal provide?",
];

export const AmmuAssistantPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const [conversations, setConversations] = useState<AIConversation[]>([]);
  const [activeConvId, setActiveConvId] = useState<number | null>(null);
  const [messages, setMessages] = useState<AIMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [statusBadge, setStatusBadge] = useState("AMMU Kitchen Twin Grounded");

  const loadConversations = async () => {
    const list = await apiRequest<AIConversation[]>("/ammu/conversations", {}, true);
    setConversations(list);
    if (list.length > 0 && !activeConvId) {
      setActiveConvId(list[0].id);
      setMessages(list[0].messages || []);
    }
  };

  useEffect(() => {
    apiRequest<any>("/ammu/status").then((s) => {
      setStatusBadge(
        s.ai_enabled ? `AMMU (${s.configured_provider})` : "AMMU (Kitchen Twin Grounded Fallback)"
      );
    });
    loadConversations();
  }, []);

  useEffect(() => {
    const q = searchParams.get("q");
    if (q) {
      sendMessage(q);
    }
  }, []);

  const sendMessage = async (textToSend?: string) => {
    const msgText = (textToSend ?? input).trim();
    if (!msgText || sending) return;
    setSending(true);
    if (!textToSend) setInput("");

    try {
      const res = await apiRequest<any>(
        "/ammu/chat",
        {
          method: "POST",
          body: JSON.stringify({
            message: msgText,
            conversation_id: activeConvId,
          }),
        },
        true
      );
      setActiveConvId(res.conversation_id);
      setStatusBadge(res.ai_status_badge);
      setMessages((prev) => [...prev, res.user_message, res.ammu_reply]);
      await loadConversations();
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="grid" style={{ gap: 18 }}>
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <AmmuAvatar size={42} />
          <div>
            <h1 style={{ fontSize: 28 }}>Ask AMMU</h1>
            <p style={{ margin: "2px 0 0", color: "var(--text-muted)", fontSize: 13 }}>
              Retrieves your live pantry, expiry alerts, budgets, and family allergies before answering.
            </p>
          </div>
        </div>
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <span className="badge badge-sage">{statusBadge}</span>
          <button
            className="btn btn-outline btn-sm"
            onClick={() => {
              setActiveConvId(null);
              setMessages([]);
            }}
          >
            + New Chat
          </button>
        </div>
      </div>

      <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
        {QUICK_PROMPTS.map((qp) => (
          <button key={qp} className="btn btn-outline btn-sm" onClick={() => sendMessage(qp)} disabled={sending}>
            <Sparkles size={12} color="#c85a32" /> {qp}
          </button>
        ))}
      </div>

      <div className="grid" style={{ gridTemplateColumns: "240px 1fr", gap: 16 }}>
        <div className="card" style={{ padding: 12, maxHeight: 520, overflowY: "auto" }}>
          <div className="label">Recent Chats</div>
          {conversations.length === 0 ? (
            <p style={{ fontSize: 12.5, color: "var(--text-muted)" }}>No conversations yet.</p>
          ) : (
            <div className="grid" style={{ gap: 6 }}>
              {conversations.map((c) => (
                <button
                  key={c.id}
                  onClick={() => {
                    setActiveConvId(c.id);
                    setMessages(c.messages || []);
                  }}
                  className={`btn btn-sm ${activeConvId === c.id ? "btn-primary" : "btn-outline"}`}
                  style={{ justifyContent: "flex-start", textAlign: "left", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}
                >
                  {c.title}
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="card" style={{ display: "flex", flexDirection: "column", minHeight: 480, maxHeight: 580 }}>
          <div style={{ flex: 1, overflowY: "auto", display: "grid", gap: 12, alignContent: "start", paddingBottom: 12 }}>
            {messages.length === 0 && (
              <div className="card-ivory" style={{ padding: 18 }}>
                <strong>Namaste! I&apos;m Ammu.</strong> Ask me what to cook with your current ingredients,
                what is expiring soon, or how to plan meals within your ₹ INR budget.
              </div>
            )}
            {messages.map((m) => (
              <div
                key={m.id}
                style={{
                  padding: 13,
                  borderRadius: 12,
                  background: m.role === "user" ? "var(--forest-800)" : "var(--bg-ivory-alt)",
                  color: m.role === "user" ? "#FAF7F0" : "var(--text-main)",
                  justifySelf: m.role === "user" ? "end" : "start",
                  maxWidth: "85%",
                  whiteSpace: "pre-wrap",
                  fontSize: 13.5,
                }}
              >
                <div style={{ fontSize: 11, fontWeight: 700, opacity: 0.75, marginBottom: 4 }}>
                  {m.role === "user" ? "You" : `AMMU · ${m.is_fallback ? "Deterministic Kitchen Twin" : m.ai_provider}`}
                </div>
                {m.content}
                {m.retrieved_context_summary && (
                  <div style={{ fontSize: 11, marginTop: 8, opacity: 0.75 }}>
                    Grounded in {String((m.retrieved_context_summary as any).pantry_items_checked ?? 0)} pantry item(s) · Allergens enforced: {((m.retrieved_context_summary as any).allergens_enforced || []).join(", ") || "none"}
                  </div>
                )}
              </div>
            ))}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            style={{ display: "flex", gap: 8, borderTop: "1px solid var(--border-subtle)", paddingTop: 12 }}
          >
            <input
              className="input"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask Ammu about today's meal, groceries, nutrition, or leftover veggies..."
            />
            <button type="submit" className="btn btn-accent" disabled={sending}>
              <Send size={15} /> {sending ? "..." : "Send"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
