# AI Structured Output Schema

The backend endpoint `POST /api/ai/board` expects the model to return strict JSON with this shape:

```json
{
  "response": "string",
  "boardUpdate": null
}
```

`boardUpdate` can be either `null` or a full board snapshot:

```json
{
  "response": "Moved a card to Done.",
  "boardUpdate": {
    "columnOrder": ["backlog", "ready", "inProgress", "review", "done"],
    "columns": {
      "backlog": { "id": "backlog", "title": "Backlog", "cardIds": [] },
      "ready": { "id": "ready", "title": "Ready", "cardIds": ["card-1"] },
      "inProgress": { "id": "inProgress", "title": "In Progress", "cardIds": [] },
      "review": { "id": "review", "title": "Review", "cardIds": [] },
      "done": { "id": "done", "title": "Done", "cardIds": ["card-2"] }
    },
    "cards": {
      "card-1": { "id": "card-1", "title": "Task A", "details": "..." },
      "card-2": { "id": "card-2", "title": "Task B", "details": "..." }
    }
  }
}
```

Validation rules enforced by backend:
- `columnOrder` cannot be empty and cannot contain duplicates.
- `columnOrder` and `columns` keys must match exactly.
- Every card must appear in exactly one column card list.
- Column titles and card titles cannot be empty.
- Card and column `id` fields must match their dictionary keys.

If validation fails, update payload is rejected and the board is not changed.

Apply flow:
- `POST /api/ai/board` returns `proposedBoardUpdate` (or `null`) and does not mutate board state.
- `POST /api/ai/board/apply` accepts `{ "boardUpdate": <full_board_state> }` and applies it transactionally.
