"use client";

import { useState } from "react";
import type { FormEvent } from "react";
import { PencilIcon, PlusIcon, TrashIcon } from "./icons";
import type { BoardSummary } from "@/lib/kanban/types";

type BoardSwitcherProps = {
  boards: BoardSummary[];
  activeBoardId: number | null;
  onSelect: (boardId: number) => void;
  onCreate: (name: string) => void;
  onRename: (boardId: number, name: string) => void;
  onDelete: (boardId: number) => void;
};

export function BoardSwitcher({ boards, activeBoardId, onSelect, onCreate, onRename, onDelete }: BoardSwitcherProps) {
  const [renamingId, setRenamingId] = useState<number | null>(null);
  const [draftName, setDraftName] = useState("");
  const [isCreating, setIsCreating] = useState(false);
  const [newBoardName, setNewBoardName] = useState("");

  function startRename(board: BoardSummary) {
    setRenamingId(board.id);
    setDraftName(board.name);
  }

  function submitRename(event: FormEvent<HTMLFormElement>, boardId: number) {
    event.preventDefault();
    const name = draftName.trim();
    if (name) {
      onRename(boardId, name);
    }
    setRenamingId(null);
  }

  function submitCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const name = newBoardName.trim();
    if (name) {
      onCreate(name);
    }
    setNewBoardName("");
    setIsCreating(false);
  }

  function handleDelete(board: BoardSummary) {
    if (globalThis.confirm(`Delete "${board.name}"? This cannot be undone.`)) {
      onDelete(board.id);
    }
  }

  return (
    <nav className="board-switcher" aria-label="Boards">
      <ul className="board-tabs">
        {boards.map((board) => (
          <li
            key={board.id}
            className={`board-tab ${board.id === activeBoardId ? "is-active" : ""}`}
            data-testid={`board-tab-item-${board.id}`}
          >
            {renamingId === board.id ? (
              <form className="rename-form" onSubmit={(event) => submitRename(event, board.id)}>
                <input
                  autoFocus
                  value={draftName}
                  onChange={(event) => setDraftName(event.target.value)}
                  maxLength={60}
                />
                <button type="submit" className="primary-action">
                  Save
                </button>
              </form>
            ) : (
              <>
                <button
                  type="button"
                  className="board-tab-name"
                  data-testid={`board-tab-${board.id}`}
                  aria-current={board.id === activeBoardId}
                  onClick={() => onSelect(board.id)}
                >
                  {board.name}
                </button>
                <span className="board-tab-actions">
                  <button
                    type="button"
                    className="icon-button"
                    title="Rename board"
                    aria-label={`Rename ${board.name}`}
                    data-testid={`rename-board-${board.id}`}
                    onClick={() => startRename(board)}
                  >
                    <PencilIcon />
                  </button>
                  <button
                    type="button"
                    className="icon-button delete-action"
                    title="Delete board"
                    aria-label={`Delete ${board.name}`}
                    data-testid={`delete-board-${board.id}`}
                    onClick={() => handleDelete(board)}
                  >
                    <TrashIcon />
                  </button>
                </span>
              </>
            )}
          </li>
        ))}
      </ul>

      {isCreating ? (
        <form className="new-board-form" onSubmit={submitCreate} data-testid="new-board-form">
          <input
            autoFocus
            value={newBoardName}
            onChange={(event) => setNewBoardName(event.target.value)}
            placeholder="Board name"
            maxLength={60}
            required
          />
          <button type="submit" className="primary-action">
            Save
          </button>
          <button type="button" className="ghost-action" onClick={() => setIsCreating(false)}>
            Cancel
          </button>
        </form>
      ) : (
        <button
          type="button"
          className="icon-button"
          title="New board"
          aria-label="New board"
          data-testid="new-board-button"
          onClick={() => setIsCreating(true)}
        >
          <PlusIcon />
        </button>
      )}
    </nav>
  );
}
