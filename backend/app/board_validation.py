from .schemas import BoardPayload


def validate_board_payload(payload: BoardPayload) -> str | None:
    if not payload.columnOrder:
        return "columnOrder must include at least one column"

    column_ids = set(payload.columnOrder)
    if len(column_ids) != len(payload.columnOrder):
        return "columnOrder cannot contain duplicates"

    if column_ids != set(payload.columns.keys()):
        return "columnOrder and columns keys must match exactly"

    card_ids = set(payload.cards.keys())
    seen_cards: set[str] = set()
    for column_id in payload.columnOrder:
        column = payload.columns[column_id]
        if column.id != column_id:
            return "Column id must match its key"
        if not column.title.strip():
            return "Column title cannot be empty"
        for card_id in column.cardIds:
            if card_id not in card_ids:
                return f"Column references unknown card '{card_id}'"
            if card_id in seen_cards:
                return "Each card must appear in exactly one column"
            seen_cards.add(card_id)

    if seen_cards != card_ids:
        return "All cards must appear in a column cardIds list"

    for card_id, card in payload.cards.items():
        if card.id != card_id:
            return "Card id must match its key"
        if not card.title.strip():
            return "Card title cannot be empty"

    return None
