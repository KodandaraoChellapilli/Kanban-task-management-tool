import { describe, expect, it } from "vitest";
import { boardReducer } from "./reducer";
import { createInitialBoardState } from "./seed";

describe("boardReducer", () => {
  it("renames a column", () => {
    const state = createInitialBoardState();
    const next = boardReducer(state, {
      type: "renameColumn",
      payload: {
        columnId: "backlog",
        title: "Ideas",
      },
    });

    expect(next.columns.backlog.title).toBe("Ideas");
    expect(state.columns.backlog.title).toBe("Backlog");
  });

  it("adds a card to a column", () => {
    const state = createInitialBoardState();
    const next = boardReducer(state, {
      type: "addCard",
      payload: {
        columnId: "review",
        cardId: "card-new",
        title: "QA pass",
        details: "Run visual and interaction checks.",
      },
    });

    expect(next.columns.review.cardIds).toContain("card-new");
    expect(next.cards["card-new"].title).toBe("QA pass");
  });

  it("deletes a card from a column", () => {
    const state = createInitialBoardState();
    const next = boardReducer(state, {
      type: "deleteCard",
      payload: {
        columnId: "backlog",
        cardId: "card-1",
      },
    });

    expect(next.columns.backlog.cardIds).not.toContain("card-1");
    expect(next.cards["card-1"]).toBeUndefined();
  });

  it("moves a card between columns", () => {
    const state = createInitialBoardState();
    const next = boardReducer(state, {
      type: "moveCard",
      payload: {
        sourceColumnId: "backlog",
        destinationColumnId: "review",
        sourceIndex: 0,
        destinationIndex: 0,
      },
    });

    expect(next.columns.backlog.cardIds).toEqual(["card-2"]);
    expect(next.columns.review.cardIds).toEqual(["card-1"]);
  });

  it("reorders cards within the same column", () => {
    const state = createInitialBoardState();
    const next = boardReducer(state, {
      type: "moveCard",
      payload: {
        sourceColumnId: "backlog",
        destinationColumnId: "backlog",
        sourceIndex: 0,
        destinationIndex: 1,
      },
    });

    expect(next.columns.backlog.cardIds).toEqual(["card-2", "card-1"]);
  });

  it("returns unchanged state for invalid move", () => {
    const state = createInitialBoardState();
    const next = boardReducer(state, {
      type: "moveCard",
      payload: {
        sourceColumnId: "missing",
        destinationColumnId: "review",
        sourceIndex: 0,
        destinationIndex: 0,
      },
    });

    expect(next).toBe(state);
  });
});

