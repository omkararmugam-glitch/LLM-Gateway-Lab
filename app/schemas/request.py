from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.config import cfg

routers = Literal["always_cheap", "always_strong", "rule_based", "learned", "cascade"]


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1, max_length=16000)


class Chat(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_default=True)
    model: Literal["auto", "mock-cheap", "mock-strong"] = "auto"
    messages: list[Message] = Field(min_length=1, max_length=64)
    router: routers = cfg.default_router
    temperature: float = Field(0, ge=0, le=2)
    max_tokens: int = Field(256, ge=1, le=2048)
    stream: bool = False
    cache: bool = True
    semantic: bool = True
    response_format: Literal["text", "json"] = "text"

    @model_validator(mode="after")
    def validate_chat(self):
        if (
            self.messages[-1].role != "user"
            or any(not m.content.strip() for m in self.messages)
            or self.tokens + self.max_tokens > 8192
        ):
            raise ValueError("Invalid messages or token limit")
        if self.model != "auto":
            self.router = "always_" + self.model.split("-")[1]
        return self

    @property
    def prompt(self):
        return self.messages[-1].content

    @property
    def tokens(self):
        return sum(4 + (len(m.content) + 3) // 4 for m in self.messages)

    @property
    def history(self):
        return [m.model_dump() for m in self.messages]
