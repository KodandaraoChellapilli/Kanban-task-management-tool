"use client";

import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import { GripIcon, TrashIcon } from "./icons";
import type { Card as KanbanCard } from "@/lib/kanban/types";

type CardProps = {
  card: KanbanCard;
  columnId: string;
  index: number;
  onDelete: (columnId: string, cardId: string) => void;
};

export function Card({ card, columnId, index, onDelete }: CardProps) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
    id: `card:${card.id}`,
    data: {
      type: "card",
      cardId: card.id,
      columnId,
      index,
    },
  });

  return (
    <article
      ref={setNodeRef}
      style={{ transform: CSS.Transform.toString(transform), transition }}
      className={`kanban-card ${isDragging ? "is-dragging" : ""}`}
      data-testid={`card-${card.id}`}
      {...attributes}
      {...listeners}
    >
      <div className="kanban-card-header">
        <h3>{card.title}</h3>
        <div className="card-actions">
          <span className="drag-handle" title="Drag to move">
            <GripIcon />
          </span>
          <button
            type="button"
            className="icon-button delete-action"
            title="Delete card"
            aria-label="Delete"
            onPointerDown={(event) => event.stopPropagation()}
            onClick={() => onDelete(columnId, card.id)}
          >
            <TrashIcon />
          </button>
        </div>
      </div>
      <p>{card.details}</p>
    </article>
  );
}

