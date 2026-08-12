"use client";

import dynamic from "next/dynamic";
import { useEffect, useReducer, useRef, useState } from "react";
import { ChatSidebar } from "@/components/ai/ChatSidebar";
import { BoardSwitcher } from "@/components/kanban/BoardSwitcher";
import { type BoardAction, boardReducer } from "@/lib/kanban/reducer";
import { createInitialBoardState } from "@/lib/kanban/seed";
import type { BoardState, BoardSummary } from "@/lib/kanban/types";

const Board = dynamic(() => import("@/components/kanban/Board").then((mod) => mod.Board), {
  ssr: false,
});

function buildCardId() {
  return `card-${globalThis.crypto.randomUUID()}`;
}

export default function Home() {
  const [authState, setAuthState] = useState<"loading" | "authorized" | "unauthorized">("loading");
  const [boardsState, setBoardsState] = useState<"loading" | "ready">("loading");
  const [loadedBoardId, setLoadedBoardId] = useState<number | null>(null);
  const [boards, setBoards] = useState<BoardSummary[]>([]);
  const [activeBoardId, setActiveBoardId] = useState<number | null>(null);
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

    async function loadBoards() {
      try {
        const response = await fetch("/api/boards", { credentials: "include" });
        if (!mounted) {
          return;
        }
        if (!response.ok) {
          if (response.status === 401) {
            setAuthState("unauthorized");
            globalThis.location.assign("/login");
            return;
          }
          setBoardsState("ready");
          setSyncMessage("Unable to load your boards.");
          return;
        }

        const boardList = (await response.json()) as BoardSummary[];
        setBoards(boardList);
        setActiveBoardId(boardList.length > 0 ? boardList[0].id : null);
        setBoardsState("ready");
      } catch {
        if (!mounted) {
          return;
        }
        setBoardsState("ready");
        setSyncMessage("Unable to load your boards.");
      }
    }

    void loadBoards();
    return () => {
      mounted = false;
    };
  }, [authState]);

  useEffect(() => {
    if (activeBoardId === null) {
      return;
    }

    let mounted = true;

    async function loadBoardContent() {
      try {
        const response = await fetch(`/api/boards/${activeBoardId}`, { credentials: "include" });
        if (!mounted) {
          return;
        }
        if (!response.ok) {
          setLoadedBoardId(activeBoardId);
          setSyncMessage("Unable to load this board.");
          return;
        }

        const board = (await response.json()) as BoardState;
        hydrateBoard(board);
        setLoadedBoardId(activeBoardId);
        setSyncMessage("All changes saved.");
      } catch {
        if (!mounted) {
          return;
        }
        setLoadedBoardId(activeBoardId);
        setSyncMessage("Unable to load this board.");
      }
    }

    void loadBoardContent();
    return () => {
      mounted = false;
    };
  }, [activeBoardId]);

  async function persistBoard(boardId: number, nextState: BoardState) {
    try {
      const response = await fetch(`/api/boards/${boardId}`, {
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
    if (activeBoardId === null) {
      return;
    }
    const currentState = stateRef.current;
    const nextState = boardReducer(currentState, action);
    if (nextState === currentState) {
      return;
    }

    hydrateBoard(nextState);
    setSyncMessage("Saving changes...");
    void persistBoard(activeBoardId, nextState);
  }

  async function handleLogout() {
    await fetch("/api/logout", { method: "POST", credentials: "include" });
    globalThis.location.assign("/login");
  }

  async function handleCreateBoard(name: string) {
    const response = await fetch("/api/boards", {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name }),
    });
    if (!response.ok) {
      setSyncMessage("Unable to create board.");
      return;
    }
    const created = (await response.json()) as BoardSummary;
    setBoards((current) => [...current, created]);
    setActiveBoardId(created.id);
  }

  async function handleRenameBoard(boardId: number, name: string) {
    const response = await fetch(`/api/boards/${boardId}`, {
      method: "PATCH",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name }),
    });
    if (!response.ok) {
      setSyncMessage("Unable to rename board.");
      return;
    }
    const updated = (await response.json()) as BoardSummary;
    setBoards((current) => current.map((board) => (board.id === boardId ? updated : board)));
  }

  async function handleDeleteBoard(boardId: number) {
    const response = await fetch(`/api/boards/${boardId}`, {
      method: "DELETE",
      credentials: "include",
    });
    if (!response.ok) {
      setSyncMessage("Unable to delete board.");
      return;
    }

    setBoards((current) => {
      const remaining = current.filter((board) => board.id !== boardId);
      if (activeBoardId === boardId) {
        setActiveBoardId(remaining.length > 0 ? remaining[0].id : null);
      }
      return remaining;
    });
  }

  if (authState === "loading" || boardsState === "loading") {
    return (
      <main className="auth-page">
        <section className="auth-card">
          <h1>Loading your boards...</h1>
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
          <p className="eyebrow">
            {boards.length} board{boards.length === 1 ? "" : "s"}
          </p>
          <h1>Kanban Project</h1>
          <p>Simple project tracking with beautiful defaults and fast card movement.</p>
          <p className="sync-status">{syncMessage}</p>
        </div>
        <div className="page-header-actions">
          <button
            className="ghost-action"
            type="button"
            onClick={() => setIsAiOpen(true)}
            disabled={activeBoardId === null}
          >
            AI Insights
          </button>
          <button className="ghost-action" type="button" onClick={handleLogout}>
            Sign out
          </button>
        </div>
      </header>

      <BoardSwitcher
        boards={boards}
        activeBoardId={activeBoardId}
        onSelect={setActiveBoardId}
        onCreate={handleCreateBoard}
        onRename={handleRenameBoard}
        onDelete={handleDeleteBoard}
      />

      <div className="workspace-layout">
        <section className="board-shell">
          {activeBoardId === null ? (
            <p className="empty-column">Create a board to get started.</p>
          ) : loadedBoardId !== activeBoardId ? (
            <p className="empty-column">Loading board...</p>
          ) : (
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
          )}
        </section>
      </div>

      {activeBoardId !== null ? (
        <ChatSidebar key={activeBoardId} boardId={activeBoardId} visible={isAiOpen} onClose={() => setIsAiOpen(false)} />
      ) : null}
    </main>
  );
}
