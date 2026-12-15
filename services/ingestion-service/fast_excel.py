"""Rust-backed fast Excel reader (python-calamine) with an openpyxl-compatible read API."""

from __future__ import annotations

import io
from typing import Any, Optional

import openpyxl
from openpyxl.utils.cell import coordinate_to_tuple

try:
    from python_calamine import CalamineWorkbook
except ImportError:  # pragma: no cover - optional runtime fallback
    CalamineWorkbook = None  # type: ignore[assignment]


def _normalize_cell_value(val: Any) -> Any:
    """Normalize blank strings and error wrappers to match openpyxl data_only=True semantics."""
    if val is None or val == "":
        return None
    return val


class FastCell:
    """Lightweight cell wrapper exposing .value matching openpyxl.cell.Cell."""

    __slots__ = ("value",)

    def __init__(self, value: Any) -> None:
        self.value = value


_EMPTY_CELL = FastCell(None)


class FastSheet:
    """Lazy 2D-grid worksheet backed by Rust CalamineWorkbook rows (1-based indexing)."""

    def __init__(self, calamine_wb: Any, sheet_name: str) -> None:
        self._wb = calamine_wb
        self.title = sheet_name
        self._rows: Optional[list[list[Any]]] = None
        self._max_row = 0
        self._max_col = 0

    def _ensure_loaded(self) -> None:
        if self._rows is not None:
            return
        sheet = self._wb.get_sheet_by_name(self.title)
        rows = sheet.to_python(skip_empty_area=False)
        self._rows = rows
        self._max_row = len(rows)
        self._max_col = max((len(r) for r in rows), default=0)

    @property
    def max_row(self) -> int:
        self._ensure_loaded()
        return self._max_row

    @property
    def max_column(self) -> int:
        self._ensure_loaded()
        return self._max_col

    def cell(self, row: int, column: int) -> FastCell:
        self._ensure_loaded()
        assert self._rows is not None
        if row < 1 or column < 1 or row > self._max_row:
            return _EMPTY_CELL
        row_vals = self._rows[row - 1]
        if column > len(row_vals):
            return _EMPTY_CELL
        val = _normalize_cell_value(row_vals[column - 1])
        return _EMPTY_CELL if val is None else FastCell(val)

    def __getitem__(self, coord: str) -> FastCell:
        r, c = coordinate_to_tuple(coord)
        return self.cell(r, c)


class FastWorkbook:
    """openpyxl-compatible read-only workbook backed by python-calamine."""

    def __init__(self, data: bytes) -> None:
        self._stream = io.BytesIO(data)
        self._wb = CalamineWorkbook.from_filelike(self._stream)
        self.sheetnames: list[str] = list(self._wb.sheet_names)
        self._sheets: dict[str, FastSheet] = {}

    def __getitem__(self, sheet_name: str) -> FastSheet:
        if sheet_name not in self._sheets:
            if sheet_name not in self.sheetnames:
                raise KeyError(f"Worksheet {sheet_name} does not exist.")
            self._sheets[sheet_name] = FastSheet(self._wb, sheet_name)
        return self._sheets[sheet_name]

    def close(self) -> None:
        self._sheets.clear()
        self._wb = None
        self._stream.close()


def load_fast_workbook(data: bytes) -> Any:
    """Load Excel value grid via Rust python-calamine, falling back cleanly to openpyxl."""
    if CalamineWorkbook is not None:
        return FastWorkbook(data)
    return openpyxl.load_workbook(io.BytesIO(data), data_only=True, read_only=True)
