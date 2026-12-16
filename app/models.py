from dataclasses import dataclass, field
from typing import Any


@dataclass
class QueryResult:
    columns: list[str] = field(default_factory=list)
    rows: list[tuple[Any, ...]] = field(default_factory=list)
    status: str = "ok"
    error_message: str | None = None
    row_count: int = 0
    duration_ms: int = 0
    result_overflow: bool = False
    # Для заданий-песочниц: сколько строк изменил скрипт студента.
    changed_rows: int | None = None

    @property
    def display_rows(self) -> list[tuple[Any, ...]]:
        return self.rows[:50]


@dataclass
class CheckResult:
    is_correct: bool | None
    status: str
    message: str
