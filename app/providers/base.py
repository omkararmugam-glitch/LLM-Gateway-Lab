from dataclasses import dataclass
from typing import Protocol

from app.schemas.request import Chat


@dataclass
class Answer:
    text: str
    input_tokens: int
    output_tokens: int
    delay_ms: float = 0
    simulated: bool = True
    billed: float | None = None


class Provider(Protocol):
    async def complete(self, q: Chat, tier: str, attempt: int = 0) -> Answer: ...


class Failure(Exception):
    pass
