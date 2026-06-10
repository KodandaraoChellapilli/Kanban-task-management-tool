"use client";

import { useMemo, useState } from "react";
import type { BoardState } from "@/lib/kanban/types";

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

type AiBoardResponse = {
  response: string;
  proposedBoardUpdate: BoardState | null;
};

type ApplyResponse = {
  ok: boolean;
  board: BoardState;
};

type ChatSidebarProps = {
  onApplyBoard: (board: BoardState) => void;
};

export function ChatSidebar({ onApplyBoard }: ChatSidebarProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [isApplying, setIsApplying] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [proposedBoardUpdate, setProposedBoardUpdate] = useState<BoardState | null>(null);
  const [showPreview, setShowPreview] = useState(false);

  const previewStats = useMemo(() => {
    if (!proposedBoardUpdate) {
      return null;
    }
    return {
      columns: proposedBoardUpdate.columnOrder.length,
      cards: Object.keys(proposedBoardUpdate.cards).length,
    };
  }, [proposedBoardUpdate]);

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
      setProposedBoardUpdate(data.proposedBoardUpdate ?? null);
      setShowPreview(Boolean(data.proposedBoardUpdate));
    } catch {
      setErrorMessage("AI request failed.");
    } finally {
      setIsSending(false);
    }
  }

  async function handleApply() {
    if (!proposedBoardUpdate || isApplying) {
      return;
    }

    setIsApplying(true);
    setErrorMessage("");
    try {
      const response = await fetch("/api/ai/board/apply", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ boardUpdate: proposedBoardUpdate }),
      });
      if (!response.ok) {
        setErrorMessage("Unable to apply AI update.");
        return;
      }
      const data = (await response.json()) as ApplyResponse;
      if (!data.ok) {
        setErrorMessage("Unable to apply AI update.");
        return;
      }
      onApplyBoard(data.board);
      setProposedBoardUpdate(null);
      setShowPreview(false);
    } catch {
      setErrorMessage("Unable to apply AI update.");
    } finally {
      setIsApplying(false);
    }
  }

  return (
    <aside className="ai-sidebar">
      <h2>AI Assistant</h2>
      <p className="ai-sidebar-copy">Ask AI to create, edit, or move cards.</p>

      <div className="ai-messages">
        {messages.length === 0 ? (
          <p className="ai-empty">No messages yet.</p>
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
          placeholder="Ask AI to update the board..."
          rows={3}
          disabled={isSending}
        />
        <button className="primary-action" type="button" onClick={handleSend} disabled={isSending}>
          {isSending ? "Sending..." : "Send"}
        </button>
      </div>

      {proposedBoardUpdate ? (
        <section className="ai-preview">
          <p className="ai-preview-title">Suggested board update ready</p>
          {previewStats ? (
            <p className="ai-preview-meta">
              {previewStats.columns} columns, {previewStats.cards} cards
            </p>
          ) : null}
          <div className="ai-preview-actions">
            <button className="ghost-action" type="button" onClick={() => setShowPreview((prev) => !prev)}>
              {showPreview ? "Hide preview" : "Preview update"}
            </button>
            <button className="primary-action" type="button" onClick={handleApply} disabled={isApplying}>
              {isApplying ? "Applying..." : "Apply suggested update"}
            </button>
          </div>
          {showPreview ? (
            <pre className="ai-preview-json">{JSON.stringify(proposedBoardUpdate, null, 2)}</pre>
          ) : null}
        </section>
      ) : null}

      {errorMessage ? <p className="ai-error">{errorMessage}</p> : null}
    </aside>
  );
}
