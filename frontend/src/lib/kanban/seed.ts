import type { BoardState } from "./types";

const baseBoardState: BoardState = {
  columnOrder: ["backlog", "ready", "inProgress", "review", "done"],
  columns: {
    backlog: {
      id: "backlog",
      title: "Backlog",
      cardIds: ["card-1", "card-2"],
    },
    ready: {
      id: "ready",
      title: "Ready",
      cardIds: ["card-3"],
    },
    inProgress: {
      id: "inProgress",
      title: "In Progress",
      cardIds: ["card-4"],
    },
    review: {
      id: "review",
      title: "Review",
      cardIds: [],
    },
    done: {
      id: "done",
      title: "Done",
      cardIds: ["card-5"],
    },
  },
  cards: {
    "card-1": {
      id: "card-1",
      title: "Design board shell",
      details: "Create a clean layout with responsive columns and spacing.",
    },
    "card-2": {
      id: "card-2",
      title: "Define Kanban palette",
      details: "Apply accent yellow, blue, purple, navy, and gray text tokens.",
    },
    "card-3": {
      id: "card-3",
      title: "Plan drag interactions",
      details: "Keep movement intuitive with clear drag handle affordances.",
    },
    "card-4": {
      id: "card-4",
      title: "Build card form",
      details: "Support title and details only, with simple validation.",
    },
    "card-5": {
      id: "card-5",
      title: "MVP scope freeze",
      details: "Exclude archive, filters, persistence, and user management.",
    },
  },
};

export function createInitialBoardState(): BoardState {
  return structuredClone(baseBoardState);
}

