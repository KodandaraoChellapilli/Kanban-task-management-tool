export type Card = {
  id: string;
  title: string;
  details: string;
};

export type Column = {
  id: string;
  title: string;
  cardIds: string[];
};

export type BoardState = {
  columns: Record<string, Column>;
  cards: Record<string, Card>;
  columnOrder: string[];
};

export type MoveCardPayload = {
  sourceColumnId: string;
  destinationColumnId: string;
  sourceIndex: number;
  destinationIndex: number;
};

export type AddCardPayload = {
  columnId: string;
  cardId: string;
  title: string;
  details: string;
};

export type BoardSummary = {
  id: number;
  name: string;
  createdAt: string;
  updatedAt: string;
};
