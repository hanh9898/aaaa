"""Config nhiều lớp: mặc định < user < repo < biến môi trường < cờ CLI."""

from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .core import ReviewError, blob

REPO_FILE = ".rv.toml"
# Repo chỉ được chỉnh cách review. Khóa nào chạy code hoặc chọn nơi gửi code đi thì không.
REPO_KEYS = {"exclude", "fail_on", "max_findings", "min_confidence"}


class Config(BaseModel):
    model_config = ConfigDict(extra="forbid")  # gõ sai tên khóa phải báo lỗi

    model: str = "anthropic:claude-sonnet-5-6"
    agent: str | None = None
    plugins: list[str] = []
    disable: list[str] = []
    exclude: list[str] = [
        r"(^|/)(dist|build|vendor|node_modules)/",
        r"\.(lock|min\.js|min\.css|map|snap|svg)$",
        r"(^|/)(package-lock\.json|pnpm-lock\.yaml)$",
    ]
    min_confidence: int = Field(80, ge=0, le=100)
    max_findings: int = Field(10, ge=1, le=50)
    fail_on: int | None = Field(None, ge=0, le=3)


def user_file() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "rv" / "config.toml"


def load(repo: Path, base: str, flags: dict[str, Any]) -> tuple[Config, dict[str, str]]:
    """Trả về config và nguồn của từng giá trị."""
    layers: list[tuple[str, dict[str, Any]]] = []
    path = user_file()
    if path.is_file():
        layers.append((str(path), parse(path.read_text(encoding="utf-8"), str(path))))
    # Đọc từ commit gốc: thay đổi đang được review không tự sửa được luật chấm nó.
    if text := blob(repo, base, REPO_FILE):
        data = parse(text, REPO_FILE)
        if banned := data.keys() - REPO_KEYS:
            raise ReviewError(f"{REPO_FILE} không được đặt: {', '.join(sorted(banned))}")
        layers.append((f"{REPO_FILE} @ {base[:8]}", data))
    if model := os.environ.get("RV_MODEL"):
        layers.append(("RV_MODEL", {"model": model}))
    layers.append(("cờ CLI", {k: v for k, v in flags.items() if v not in (None, [])}))

    values: dict[str, Any] = {}
    source = dict.fromkeys(Config.model_fields, "mặc định")
    for name, data in layers:
        values |= data
        source |= dict.fromkeys(data, name)
    try:
        return Config(**values), source
    except ValidationError as exc:
        lines = [f"{e['loc'][0]} ({source.get(str(e['loc'][0]), '?')}): {e['msg']}" for e in exc.errors()]
        raise ReviewError("Config sai:\n" + "\n".join(lines)) from None


def parse(text: str, name: str) -> dict[str, Any]:
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise ReviewError(f"{name}: {exc}") from None
