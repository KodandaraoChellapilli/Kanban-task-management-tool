import type { AddCardPayload, BoardState, MoveCardPayload } from "./types";
import { arrayMove } from "@dnd-kit/sortable";

type HydrateBoardAction = {
  type: "hydrateBoard";
  payload: BoardState;
};

type RenameColumnAction = {
  type: "renameColumn";
  payload: {
    columnId: string;
    title: string;
  };
};

type AddCardAction = {
  type: "addCard";
  payload: AddCardPayload;
};

type DeleteCardAction = {
  type: "deleteCard";
  payload: {
    columnId: string;
    cardId: string;
  };
};

type MoveCardAction = {
  type: "moveCard";
  payload: MoveCardPayload;
};

export type BoardAction =
  | HydrateBoardAction
  | RenameColumnAction
  | AddCardAction
  | DeleteCardAction
  | MoveCardAction;

export function boardReducer(state: BoardState, action: BoardAction): BoardState {
  switch (action.type) {
    case "hydrateBoard":
      return action.payload;
    case "renameColumn": {
      const { columnId, title } = action.payload;
      const trimmed = title.trim();
      if (!trimmed || !state.columns[columnId]) {
        return state;
      }

      return {
        ...state,
        columns: {
          ...state.columns,
          [columnId]: {
            ...state.columns[columnId],
            title: trimmed,
          },
        },
      };
    }
    case "addCard": {
      const { columnId, cardId, title, details } = action.payload;
      const column = state.columns[columnId];
      if (!column || !title.trim() || !details.trim()) {
        return state;
      }

      return {
        ...state,
        cards: {
          ...state.cards,
          [cardId]: {
            id: cardId,
            title: title.trim(),
            details: details.trim(),
          },
        },
        columns: {
          ...state.columns,
          [columnId]: {
            ...column,
            cardIds: [...column.cardIds, cardId],
          },
        },
      };
    }
    case "deleteCard": {
      const { columnId, cardId } = action.payload;
      const column = state.columns[columnId];
      if (!column || !state.cards[cardId]) {
        return state;
      }

      const nextCards = { ...state.cards };
      delete nextCards[cardId];

      return {
        ...state,
        cards: nextCards,
        columns: {
          ...state.columns,
          [columnId]: {
            ...column,
            cardIds: column.cardIds.filter((id) => id !== cardId),
          },
        },
      };
    }
    case "moveCard": {
      const { sourceColumnId, destinationColumnId, sourceIndex, destinationIndex } = action.payload;
      const sourceColumn = state.columns[sourceColumnId];
      const destinationColumn = state.columns[destinationColumnId];

      if (!sourceColumn || !destinationColumn) {
        return state;
      }

      if (sourceIndex < 0 || sourceIndex >= sourceColumn.cardIds.length || destinationIndex < 0) {
        return state;
      }

      if (sourceColumnId === destinationColumnId) {
        if (sourceIndex === destinationIndex) {
          return state;
        }

        const nextCardIds = arrayMove(
          sourceColumn.cardIds,
          sourceIndex,
          Math.min(destinationIndex, sourceColumn.cardIds.length - 1),
        );

        return {
          ...state,
          columns: {
            ...state.columns,
            [sourceColumnId]: {
              ...sourceColumn,
              cardIds: nextCardIds,
            },
          },
        };
      }

      const sourceCardIds = [...sourceColumn.cardIds];
      const [movedCardId] = sourceCardIds.splice(sourceIndex, 1);
      if (!movedCardId) {
        return state;
      }

      const destinationCardIds = [...destinationColumn.cardIds];
      destinationCardIds.splice(Math.min(destinationIndex, destinationCardIds.length), 0, movedCardId);

      return {
        ...state,
        columns: {
          ...state.columns,
          [sourceColumnId]: {
            ...sourceColumn,
            cardIds: sourceCardIds,
          },
          [destinationColumnId]: {
            ...destinationColumn,
            cardIds: destinationCardIds,
          },
        },
      };
    }
    default:
      return state;
  }
}

