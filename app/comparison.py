from collections import Counter
from typing import Any

from .models import CheckResult, QueryResult


def _canonical_value(value: Any) -> tuple[str, Any]:
    if value is None:
        return ("null", None)
    if isinstance(value, (int, float)):
        return ("number", value)
    if isinstance(value, str):
        return ("text", value)
    if isinstance(value, bytes):
        return ("blob", value)
    return (type(value).__name__, repr(value))


def _canonical_rows(rows: list[tuple[Any, ...]]):
    return Counter(
        tuple(_canonical_value(value) for value in row)
        for row in rows
    )


def compare_results(
    actual: QueryResult,
    expected: QueryResult,
    order_matters: bool,
) -> CheckResult:
    if actual.columns != expected.columns:
        expected_names = ", ".join(expected.columns)
        return CheckResult(
            False,
            "incorrect",
            "Названия или порядок столбцов не совпадают. "
            f"Ожидались: {expected_names}.",
        )
    if actual.row_count != expected.row_count:
        return CheckResult(
            False,
            "incorrect",
            "Количество строк не совпадает: "
            f"получено {actual.row_count}, ожидалось {expected.row_count}.",
        )
    if order_matters:
        actual_rows = [tuple(_canonical_value(v) for v in row) for row in actual.rows]
        expected_rows = [tuple(_canonical_value(v) for v in row) for row in expected.rows]
        if actual_rows != expected_rows:
            return CheckResult(
                False,
                "incorrect",
                "Значения или порядок строк не совпадают с условием задания.",
            )
    elif _canonical_rows(actual.rows) != _canonical_rows(expected.rows):
        return CheckResult(
            False,
            "incorrect",
            "Набор строк или количество дубликатов не совпадает с эталоном.",
        )
    return CheckResult(True, "correct", "Верно! Результат совпадает с эталоном.")
