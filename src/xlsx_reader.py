"""Чтение .xlsx без внешних зависимостей (stdlib)."""
from __future__ import annotations

import re
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from typing import Any, List, Optional

_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
_CELL = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}c"
_ROW = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row"
_VAL = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}v"


def read_xlsx(path: str, sheet_index: int = 0) -> List[List[Any]]:
    with zipfile.ZipFile(path) as zf:
        shared: List[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root.findall(".//m:si", _NS):
                parts = [
                    (t.text or "")
                    for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")
                ]
                shared.append("".join(parts))

        sheet_name = f"xl/worksheets/sheet{sheet_index + 1}.xml"
        sheet = ET.fromstring(zf.read(sheet_name))
        rows: List[List[Any]] = []
        for row_el in sheet.iter(_ROW):
            vals: List[Any] = []
            for cell in row_el.findall(_CELL):
                ref_type = cell.get("t")
                val_el = cell.find(_VAL)
                if val_el is None or val_el.text is None:
                    vals.append("")
                elif ref_type == "s":
                    vals.append(shared[int(val_el.text)])
                else:
                    raw = val_el.text
                    if re.fullmatch(r"-?\d+", raw or ""):
                        vals.append(int(raw))
                    elif re.fullmatch(r"-?\d+\.\d+", raw or ""):
                        vals.append(float(raw))
                    else:
                        vals.append(raw)
            rows.append(vals)
        return rows


def rows_to_dicts(rows: List[List[Any]]) -> List[dict]:
    if not rows:
        return []
    headers = [str(h).strip() for h in rows[0]]
    result: List[dict] = []
    for row in rows[1:]:
        if not any(str(v).strip() for v in row if v is not None and str(v).strip()):
            continue
        item = {}
        for i, h in enumerate(headers):
            if not h:
                continue
            item[h] = row[i] if i < len(row) else ""
        result.append(item)
    return result


def excel_date_to_str(value: Any) -> str:
    if value is None or str(value).strip() == "":
        return ""
    if isinstance(value, str) and re.match(r"\d{1,2}\.\d{1,2}\.\d{4}", value.strip()):
        return value.strip()
    try:
        num = float(value)
        base = datetime(1899, 12, 30)
        return (base + timedelta(days=num)).strftime("%d.%m.%Y")
    except (TypeError, ValueError):
        return str(value)


def to_float(value: Any, default: float = 0.0) -> float:
    if value is None or str(value).strip() == "":
        return default
    try:
        return float(str(value).replace(",", ".").replace(" ", ""))
    except ValueError:
        return default


def to_int(value: Any, default: int = 0) -> int:
    if value is None or str(value).strip() == "":
        return default
    try:
        return int(float(str(value).replace(",", ".")))
    except ValueError:
        return default
