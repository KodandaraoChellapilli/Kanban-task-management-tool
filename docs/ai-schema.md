# AI Structured Output Schema

The backend endpoint `POST /api/ai/board` expects the model to return strict JSON with this shape:

```json
{
  "response": "string",
  "insights": {
    "summary": "...",
    "risk": "..."
  }
}
```

The AI assistant is read-only. It uses the current board only to analyze status, identify risks, and generate summaries. It must not propose any direct board modifications.

Validation rules enforced by backend:
- The response must be valid JSON.
- The response must not include a `boardUpdate` field.
- `response` must be a non-empty string.
- `insights` must be an object or omitted.

The AI endpoint returns only analysis and suggestions. It does not modify board state.
