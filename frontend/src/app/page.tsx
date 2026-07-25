"use client";

import dynamic from "next/dynamic";
import { useEffect, useReducer, useRef, useState } from "react";
import { ChatSidebar } from "@/components/ai/ChatSidebar";
import { type BoardAction, boardReducer } from "@/lib/kanban/reducer";
import { createInitialBoardState } from "@/lib/kanban/seed";
import type { BoardState } from "@/lib/kanban/types";

const Board = dynamic(() => import("@/components/kanban/Board").then((mod) => mod.Board), {
  ssr: false,
});

function buildCardId() {
  return `card-${globalThis.crypto.randomUUID()}`;
}

export default function Home() {
  const [authState, setAuthState] = useState<"loading" | "authorized" | "unauthorized">("loading");
  const [boardState, setBoardState] = useState<"loading" | "ready">("loading");
  const [isAiOpen, setIsAiOpen] = useState(false);
  const [syncMessage, setSyncMessage] = useState("Loading saved board...");
  const [state, dispatch] = useReducer(boardReducer, undefined, createInitialBoardState);
  const stateRef = useRef(state);

  useEffect(() => {
    stateRef.current = state;
  }, [state]);

  useEffect(() => {
    let mounted = true;

    async function verifySession() {
      try {
        const response = await fetch("/api/me", { credentials: "include" });
        if (!mounted) {
          return;
        }
        if (!response.ok) {
          setAuthState("unauthorized");
          globalThis.location.assign("/login");
          return;
        }
        setAuthState("authorized");
      } catch {
        if (!mounted) {
          return;
        }
        setAuthState("unauthorized");
        globalThis.location.assign("/login");
      }
    }

    void verifySession();
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    if (authState !== "authorized") {
      return;
    }

    let mounted = true;

    async function loadBoard() {
      try {
        const response = await fetch("/api/board/me", { credentials: "include" });
        if (!mounted) {
          return;
        }
        if (!response.ok) {
          if (response.status === 401) {
            setAuthState("unauthorized");
            globalThis.location.assign("/login");
            return;
          }
          setBoardState("ready");
          setSyncMessage("Loaded local board. Unable to load saved board.");
          return;
        }

        const board = (await response.json()) as BoardState;
        dispatch({ type: "hydrateBoard", payload: board });
        setBoardState("ready");
        setSyncMessage("All changes saved.");
      } catch {
        if (!mounted) {
          return;
        }
        setBoardState("ready");
        setSyncMessage("Loaded local board. Unable to load saved board.");
      }
    }

    void loadBoard();
    return () => {
      mounted = false;
    };
  }, [authState]);

  async function persistBoard(nextState: BoardState) {
    try {
      const response = await fetch("/api/board/me", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(nextState),
      });
      if (!response.ok) {
        setSyncMessage("Unable to save changes.");
        return;
      }
      setSyncMessage("All changes saved.");
    } catch {
      setSyncMessage("Unable to save changes.");
    }
  }

  function hydrateBoard(nextState: BoardState) {
    stateRef.current = nextState;
    dispatch({ type: "hydrateBoard", payload: nextState });
  }

  function applyBoardAction(action: BoardAction) {
    const currentState = stateRef.current;
    const nextState = boardReducer(currentState, action);
    if (nextState === currentState) {
      return;
    }

    hydrateBoard(nextState);
    setSyncMessage("Saving changes...");
    void persistBoard(nextState);
  }

  async function handleLogout() {
    await fetch("/api/logout", { method: "POST", credentials: "include" });
    globalThis.location.assign("/login");
  }

  if (authState === "loading" || boardState === "loading") {
    return (
      <main className="auth-page">
        <section className="auth-card">
          <h1>Loading board...</h1>
        </section>
      </main>
    );
  }
  if (authState === "unauthorized") {
    return null;
  }

  return (
    <main className="kanban-page">
      <header className="page-header">
        <div>
          <p className="eyebrow">Single board</p>
          <h1>Kanban Project</h1>
          <p>Simple project tracking with beautiful defaults and fast card movement.</p>
          <p className="sync-status">{syncMessage}</p>
        </div>
        <div className="page-header-actions">
          <button className="ghost-action" type="button" onClick={() => setIsAiOpen(true)}>
            AI Insights
          </button>
          <button className="ghost-action" type="button" onClick={handleLogout}>
            Sign out
          </button>
        </div>
      </header>

      <div className="workspace-layout">
        <section className="board-shell">
          <Board
            state={state}
            onRenameColumn={(columnId, title) => {
              applyBoardAction({ type: "renameColumn", payload: { columnId, title } });
            }}
            onAddCard={(columnId, title, details) => {
              applyBoardAction({
                type: "addCard",
                payload: {
                  columnId,
                  title,
                  details,
                  cardId: buildCardId(),
                },
              });
            }}
            onDeleteCard={(columnId, cardId) => {
              applyBoardAction({ type: "deleteCard", payload: { columnId, cardId } });
            }}
            onMoveCard={(payload) => {
              applyBoardAction({ type: "moveCard", payload });
            }}
          />
        </section>
      </div>

      <ChatSidebar visible={isAiOpen} onClose={() => setIsAiOpen(false)} />
    </main>
  );
}
