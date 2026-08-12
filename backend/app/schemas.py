from pydantic import BaseModel, Field


class LoginPayload(BaseModel):
    username: str
    password: str


class RegisterPayload(BaseModel):
    username: str
    password: str


class BoardCardPayload(BaseModel):
    id: str
    title: str
    details: str


class BoardColumnPayload(BaseModel):
    id: str
    title: str
    cardIds: list[str]


class BoardPayload(BaseModel):
    columnOrder: list[str]
    columns: dict[str, BoardColumnPayload]
    cards: dict[str, BoardCardPayload]


class BoardCreatePayload(BaseModel):
    name: str


class BoardRenamePayload(BaseModel):
    name: str


class AiTestPayload(BaseModel):
    prompt: str


class AiChatMessagePayload(BaseModel):
    role: str
    content: str


class AiBoardRequestPayload(BaseModel):
    boardId: int
    question: str
    history: list[AiChatMessagePayload] = Field(default_factory=list)


class AiStructuredOutput(BaseModel):
    response: str
    insights: dict[str, str] | None = None
