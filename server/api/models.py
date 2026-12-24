"""Payloads Pydantic da API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ModePayload(BaseModel):
    mode: str


class ModesPayload(BaseModel):
    modes: list[str] = Field(default_factory=list)


class KeysPayload(BaseModel):
    keys: list[str] = Field(default_factory=list)


class LoopIntervalPayload(BaseModel):
    seconds: float


class MimicPayload(BaseModel):
    action: str = "record"
    recording: str | None = None
    loop: bool | None = None


class MimicReactionPayload(BaseModel):
    message: str
    keys: list[str] = Field(default_factory=list)
    behavior: str = "once"


class KeyPayload(BaseModel):
    key: str


class CrazyPayload(BaseModel):
    rules: list[dict] = Field(default_factory=list)


class CalibrationOptionsPayload(BaseModel):
    cols: int = 5
    rows: int = 4
    options: dict[str, bool] = Field(default_factory=dict)


class NicknamePayload(BaseModel):
    nickname: str


class AvatarPayload(BaseModel):
    image: str
