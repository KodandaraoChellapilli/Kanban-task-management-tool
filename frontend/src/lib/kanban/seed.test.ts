import { describe, expect, it } from "vitest";
import { createInitialBoardState } from "./seed";

describe("createInitialBoardState", () => {
  it("builds exactly five columns in fixed order", () => {
    const state = createInitialBoardState();

    expect(state.columnOrder).toEqual(["backlog", "ready", "inProgress", "review", "done"]);
    expect(Object.keys(state.columns)).toHaveLength(5);
  });

  it("returns a fresh clone every time", () => {
    const first = createInitialBoardState();
    const second = createInitialBoardState();

    first.columns.backlog.title = "Mutated";
    first.columns.backlog.cardIds.push("extra");

    expect(second.columns.backlog.title).toBe("Backlog");
    expect(second.columns.backlog.cardIds).not.toContain("extra");
  });
});

