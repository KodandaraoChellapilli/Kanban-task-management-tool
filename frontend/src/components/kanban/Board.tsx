"use client";

import {
  DndContext,
  DragEndEvent,
  KeyboardSensor,
  PointerSensor,
  closestCenter,
  useSensor,
  useSensors,
} from "@dnd-kit/core";
import { sortableKeyboardCoordinates } from "@dnd-kit/sortable";
import { Column } from "./Column";
import type { BoardState } from "@/lib/kanban/types";

type BoardProps = {
  state: BoardState;
  onRenameColumn: (columnId: string, title: string) => void;
  onAddCard: (columnId: string, title: string, details: string) => void;
  onDeleteCard: (columnId: string, cardId: string) => void;
  onMoveCard: (payload: {
    sourceColumnId: string;
    destinationColumnId: string;
    sourceIndex: number;
    destinationIndex: number;
  }) => void;
};

type DragData = {
  type: "card" | "column";
  columnId: string;
  index?: number;
};

export function Board({ state, onRenameColumn, onAddCard, onDeleteCard, onMoveCard }: BoardProps) {
  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: { distance: 8 },
    }),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates,
    }),
  );

  const handleDragEnd = ({ active, over }: DragEndEvent) => {
    if (!over) {
      return;
    }

    const activeData = active.data.current as DragData | undefined;
    const overData = over.data.current as DragData | undefined;
    if (!activeData || !overData || activeData.type !== "card") {
      return;
    }

    const sourceColumnId = activeData.columnId;
    const sourceIndex = activeData.index ?? -1;
    if (sourceIndex < 0) {
      return;
    }

    const destinationColumnId = overData.columnId;
    const destinationIndex =
      overData.type === "card"
        ? overData.index ?? state.columns[destinationColumnId].cardIds.length
        : state.columns[destinationColumnId].cardIds.length;

    if (sourceColumnId === destinationColumnId && sourceIndex === destinationIndex) {
      return;
    }

    onMoveCard({
      sourceColumnId,
      destinationColumnId,
      sourceIndex,
      destinationIndex,
    });
  };

  return (
    <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
      <div className="kanban-columns">
        {state.columnOrder.map((columnId) => {
          const column = state.columns[columnId];
          const cards = column.cardIds.map((cardId) => state.cards[cardId]).filter(Boolean);

          return (
            <Column
              key={column.id}
              column={column}
              cards={cards}
              onRename={onRenameColumn}
              onAddCard={onAddCard}
              onDeleteCard={onDeleteCard}
            />
          );
        })}
      </div>
    </DndContext>
  );
}

