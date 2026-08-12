"use client";

import { useState } from "react";

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

type AiBoardResponse = {
  response: string;
  insights?: Record<string, string> | null;
};

type ChatSidebarProps = {
  boardId: number;
  visible: boolean;
  onClose: () => void;
};

export function ChatSidebar({ boardId, visible, onClose }: ChatSidebarProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [insights, setInsights] = useState<Record<string, string> | null>(null);

  async function handleSend() {
    const question = input.trim();
    if (!question || isSending) {
      return;
    }

    const nextMessages = [...messages, { role: "user" as const, content: question }];
    setMessages(nextMessages);
    setInput("");
    setErrorMessage("");
    setIsSending(true);

    try {
      const response = await fetch("/api/ai/board", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          boardId,
          question,
          history: nextMessages.slice(0, -1),
        }),
      });

      if (!response.ok) {
        setErrorMessage("AI request failed.");
        return;
      }

      const data = (await response.json()) as AiBoardResponse;
      setMessages((current) => [...current, { role: "assistant", content: data.response }]);
      setInsights(data.insights ?? null);
    } catch {
      setErrorMessage("AI request failed.");
    } finally {
      setIsSending(false);
    }
  }


  if (!visible) {
    return null;
  }

  return (
    <aside className="ai-sidebar ai-drawer">
      <div className="ai-drawer-header">
        <div>
          <h2>AI Insights</h2>
          <p className="ai-sidebar-copy">
            Ask AI questions about the board and see read-only insights. AI will not modify cards, columns, or board state.
          </p>
        </div>
        <button className="ghost-action ai-close-button" type="button" onClick={onClose}>
          Close
        </button>
      </div>

      <div className="ai-messages">
        {messages.length === 0 ? (
          <p className="ai-empty">Ask a question like “What should I work on next?”</p>
        ) : (
          messages.map((message, index) => (
            <div key={`${message.role}-${index}`} className={`ai-message ai-message-${message.role}`}>
              <strong>{message.role === "user" ? "You" : "AI"}:</strong> {message.content}
            </div>
          ))
        )}
      </div>

      <div className="ai-composer">
        <textarea
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="Ask AI about board status..."
          rows={3}
          disabled={isSending}
        />
        <button className="primary-action" type="button" onClick={handleSend} disabled={isSending}>
          {isSending ? "Sending..." : "Send"}
        </button>
      </div>

      {insights ? (
        <section className="ai-insights">
          <h3>AI Insights</h3>
          <ul>
            {Object.entries(insights).map(([key, value]) => (
              <li key={key} className="ai-insight-item">
                <strong>{key.replace(/([A-Z])/g, " $1").trim()}:</strong> {value}
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {errorMessage ? <p className="ai-error">{errorMessage}</p> : null}
    </aside>
  );
}
