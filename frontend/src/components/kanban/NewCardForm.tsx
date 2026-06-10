"use client";

import { useState } from "react";
import type { FormEvent } from "react";

type NewCardFormProps = {
  columnId: string;
  onSubmit: (columnId: string, title: string, details: string) => void;
};

export function NewCardForm({ columnId, onSubmit }: NewCardFormProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [details, setDetails] = useState("");

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    onSubmit(columnId, title, details);
    setTitle("");
    setDetails("");
    setIsOpen(false);
  };

  if (!isOpen) {
    return (
      <button
        type="button"
        className="add-card-button"
        data-testid={`add-card-${columnId}`}
        onClick={() => setIsOpen(true)}
      >
        Add card
      </button>
    );
  }

  return (
    <form className="new-card-form" onSubmit={handleSubmit} data-testid={`new-card-form-${columnId}`}>
      <input
        value={title}
        onChange={(event) => setTitle(event.target.value)}
        placeholder="Card title"
        maxLength={80}
        required
      />
      <textarea
        value={details}
        onChange={(event) => setDetails(event.target.value)}
        placeholder="Card details"
        rows={3}
        maxLength={280}
        required
      />
      <div className="new-card-actions">
        <button type="submit" className="primary-action">
          Save
        </button>
        <button type="button" className="ghost-action" onClick={() => setIsOpen(false)}>
          Cancel
        </button>
      </div>
    </form>
  );
}

