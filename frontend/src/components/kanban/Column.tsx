"use client";

import { SortableContext, verticalListSortingStrategy } from "@dnd-kit/sortable";
import { useDroppable } from "@dnd-kit/core";
import { useState } from "react";
import type { FormEvent } from "react";
import { Card } from "./Card";
import { NewCardForm } from "./NewCardForm";
import { PencilIcon } from "./icons";
import type { Card as KanbanCard, Column as KanbanColumn } from "@/lib/kanban/types";

type ColumnProps = {
  column: KanbanColumn;
  cards: KanbanCard[];
  onRename: (columnId: string, title: string) => void;
  onAddCard: (columnId: string, title: string, details: string) => void;
  onDeleteCard: (columnId: string, cardId: string) => void;
};

export function Column({ column, cards, onRename, onAddCard, onDeleteCard }: ColumnProps) {
  const [draftTitle, setDraftTitle] = useState(column.title);
  const [isEditingTitle, setIsEditingTitle] = useState(false);
  const { setNodeRef, isOver } = useDroppable({
    id: `column:${column.id}`,
    data: {
      type: "column",
      columnId: column.id,
    },
  });

  const handleRenameSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    onRename(column.id, draftTitle);
    setIsEditingTitle(false);
  };

  return (
    <section ref={setNodeRef} className={`kanban-column ${isOver ? "is-over" : ""}`} data-testid={`column-${column.id}`}>
      <div className="column-header">
        {isEditingTitle ? (
          <form className="rename-form" onSubmit={handleRenameSubmit}>
            <input value={draftTitle} onChange={(event) => setDraftTitle(event.target.value)} maxLength={28} />
            <button type="submit" className="primary-action">
              Save
            </button>
          </form>
        ) : (
          <>
            <h2 data-testid={`column-title-${column.id}`}>{column.title}</h2>
            <button
              type="button"
              className="icon-button"
              title="Rename column"
              aria-label="Rename column"
              data-testid={`rename-column-${column.id}`}
              onClick={() => setIsEditingTitle(true)}
            >
              <PencilIcon />
            </button>
          </>
        )}
      </div>

      <SortableContext items={cards.map((card) => `card:${card.id}`)} strategy={verticalListSortingStrategy}>
        <div className="column-cards">
          {cards.map((card, index) => (
            <Card key={card.id} card={card} columnId={column.id} index={index} onDelete={onDeleteCard} />
          ))}
          {cards.length === 0 ? <p className="empty-column">Drop a card here</p> : null}
        </div>
      </SortableContext>

      <NewCardForm columnId={column.id} onSubmit={onAddCard} />
    </section>
  );
}

