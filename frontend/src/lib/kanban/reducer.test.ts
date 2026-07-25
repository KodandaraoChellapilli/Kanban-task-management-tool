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

  it("ignores a rename with a blank title", () => {
    const state = createInitialBoardState();
    const next = boardReducer(state, {
      type: "renameColumn",
      payload: {
        columnId: "backlog",
        title: "   ",
      },
    });

    expect(next).toBe(state);
  });

  it("ignores a rename for an unknown column", () => {
    const state = createInitialBoardState();
    const next = boardReducer(state, {
      type: "renameColumn",
      payload: {
        columnId: "missing",
        title: "Ideas",
      },
    });

    expect(next).toBe(state);
  });

  it("ignores adding a card to an unknown column", () => {
    const state = createInitialBoardState();
    const next = boardReducer(state, {
      type: "addCard",
      payload: {
        columnId: "missing",
        cardId: "card-new",
        title: "QA pass",
        details: "Run visual and interaction checks.",
      },
    });

    expect(next).toBe(state);
  });

  it("ignores adding a card with a blank title or details", () => {
    const state = createInitialBoardState();

    const blankTitle = boardReducer(state, {
      type: "addCard",
      payload: {
        columnId: "review",
        cardId: "card-new",
        title: "  ",
        details: "Run visual and interaction checks.",
      },
    });
    expect(blankTitle).toBe(state);

    const blankDetails = boardReducer(state, {
      type: "addCard",
      payload: {
        columnId: "review",
        cardId: "card-new",
        title: "QA pass",
        details: "  ",
      },
    });
    expect(blankDetails).toBe(state);
  });

  it("ignores deleting a card from an unknown column", () => {
    const state = createInitialBoardState();
    const next = boardReducer(state, {
      type: "deleteCard",
      payload: {
        columnId: "missing",
        cardId: "card-1",
      },
    });

    expect(next).toBe(state);
  });

  it("ignores deleting a card that no longer exists", () => {
    const state = createInitialBoardState();
    const next = boardReducer(state, {
      type: "deleteCard",
      payload: {
        columnId: "backlog",
        cardId: "missing-card",
      },
    });

    expect(next).toBe(state);
  });

  it("ignores a move with an out-of-range source or destination index", () => {
    const state = createInitialBoardState();

    const negativeSource = boardReducer(state, {
      type: "moveCard",
      payload: {
        sourceColumnId: "backlog",
        destinationColumnId: "review",
        sourceIndex: -1,
        destinationIndex: 0,
      },
    });
    expect(negativeSource).toBe(state);

    const tooLargeSource = boardReducer(state, {
      type: "moveCard",
      payload: {
        sourceColumnId: "backlog",
        destinationColumnId: "review",
        sourceIndex: 99,
        destinationIndex: 0,
      },
    });
    expect(tooLargeSource).toBe(state);

    const negativeDestination = boardReducer(state, {
      type: "moveCard",
      payload: {
        sourceColumnId: "backlog",
        destinationColumnId: "review",
        sourceIndex: 0,
        destinationIndex: -1,
      },
    });
    expect(negativeDestination).toBe(state);
  });

  it("ignores a same-column move to the same index", () => {
    const state = createInitialBoardState();
    const next = boardReducer(state, {
      type: "moveCard",
      payload: {
        sourceColumnId: "backlog",
        destinationColumnId: "backlog",
        sourceIndex: 0,
        destinationIndex: 0,
      },
    });

    expect(next).toBe(state);
  });

  it("returns the same state for an unrecognized action type", () => {
    const state = createInitialBoardState();
    const next = boardReducer(state, {
      type: "unknownAction",
    } as unknown as Parameters<typeof boardReducer>[1]);

    expect(next).toBe(state);
  });
});

