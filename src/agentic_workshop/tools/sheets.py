from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from openpyxl import Workbook, load_workbook


def _load_workbook(workbook_path: Path) -> Workbook:
    workbook_path.parent.mkdir(parents=True, exist_ok=True)
    if workbook_path.exists():
        return load_workbook(workbook_path)
    workbook = Workbook()
    if workbook.active.title == "Sheet" and len(workbook.sheetnames) == 1:
        pass
    return workbook


def append_dict_row(workbook_path: Path, sheet_name: str, row: Mapping[str, Any]) -> dict[str, Any]:
    """Append a dictionary row to an Excel sheet and keep the header row in sync."""

    workbook = _load_workbook(workbook_path)
    if sheet_name in workbook.sheetnames:
        sheet = workbook[sheet_name]
    else:
        sheet = workbook.create_sheet(sheet_name)
        if len(workbook.sheetnames) > 1 and workbook["Sheet"].max_row == 1 and workbook["Sheet"].max_column == 1 and workbook["Sheet"].cell(1, 1).value is None:
            workbook.remove(workbook["Sheet"])

    headers = [cell.value for cell in sheet[1] if cell.value is not None] if sheet.max_row else []
    if not headers:
        headers = list(row.keys())
        sheet.append(headers)
    else:
        extra_headers = [key for key in row.keys() if key not in headers]
        if extra_headers:
            headers = headers + extra_headers
            for column_index, header in enumerate(headers, start=1):
                sheet.cell(row=1, column=column_index, value=header)

    sheet.append([row.get(header, "") for header in headers])
    workbook.save(workbook_path)
    return {"status": "appended", "sheet": sheet_name, "headers": headers}


def read_rows(workbook_path: Path, sheet_name: str, limit: int = 10) -> list[dict[str, Any]]:
    """Read rows from an Excel sheet as dictionaries."""

    if not workbook_path.exists():
        return []
    workbook = load_workbook(workbook_path, data_only=True)
    if sheet_name not in workbook.sheetnames:
        return []
    sheet = workbook[sheet_name]
    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(cell) if cell is not None else "" for cell in rows[0]]
    result: list[dict[str, Any]] = []
    for values in rows[1 : limit + 1]:
        record = {headers[index]: value for index, value in enumerate(values) if index < len(headers) and headers[index]}
        if record:
            result.append(record)
    return result
