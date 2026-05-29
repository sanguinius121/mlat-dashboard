import csv
import io
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

STATUS_MESSAGES = {
    "ok": "Đọc file thành công",
    "not_found": "Không tìm thấy file",
    "not_readable": "Không có quyền đọc file",
    "empty": "File CSV rỗng hoặc sai định dạng",
    "invalid_json": "File JSON không hợp lệ",
    "not_configured": "Đường dẫn chưa được cấu hình"
}


def _path_status(path: str) -> Tuple[bool, Dict[str, Any]]:
    if not path or not str(path).strip():
        return False, {"ok": False, "message": STATUS_MESSAGES["not_configured"], "path": path}

    p = Path(path)
    if not p.exists():
        return False, {"ok": False, "message": STATUS_MESSAGES["not_found"], "path": path}
    if not p.is_file():
        return False, {"ok": False, "message": STATUS_MESSAGES["not_found"], "path": path}
    if not os.access(p, os.R_OK):
        return False, {"ok": False, "message": STATUS_MESSAGES["not_readable"], "path": path}

    try:
        size = p.stat().st_size
    except OSError:
        return False, {"ok": False, "message": STATUS_MESSAGES["not_readable"], "path": path}

    if size == 0:
        return False, {"ok": False, "message": STATUS_MESSAGES["empty"], "path": path}

    return True, {"ok": True, "message": STATUS_MESSAGES["ok"], "path": path, "size": size}


def load_json_file(path: str) -> Tuple[Any, Dict[str, Any]]:
    valid, status = _path_status(path)
    if not valid:
        status["valid_json"] = False
        return None, status

    try:
        text = Path(path).read_text(encoding="utf-8")
    except Exception:
        return None, {"ok": False, "message": STATUS_MESSAGES["not_readable"], "path": path}

    try:
        data = json.loads(text)
        status["valid_json"] = True
        return data, status
    except json.JSONDecodeError:
        return None, {"ok": False, "message": STATUS_MESSAGES["invalid_json"], "path": path, "valid_json": False}


def _normalize_header(header: str) -> str:
    return re.sub(r"[^a-z0-9_]+", "_", header.strip().lower())


def _detect_header_row(fieldnames: List[str]) -> bool:
    header_candidates = {
        "icao",
        "hex",
        "address",
        "aircraft",
        "aircraft_id",
        "timestamp",
        "time",
        "last_seen",
        "seen",
        "lat",
        "lon",
        "latitude",
        "longitude",
        "altitude",
        "callsign",
        "flight",
        "squawk",
        "receivers",
        "stations"
    }
    normalized = {_normalize_header(h) for h in fieldnames}
    return bool(header_candidates.intersection(normalized))


def _load_csv_text(path: str) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    valid, status = _path_status(path)
    if not valid:
        return [], status

    try:
        raw_text = Path(path).read_text(encoding="utf-8", errors="replace")
    except Exception:
        return [], {"ok": False, "message": STATUS_MESSAGES["not_readable"], "path": path}

    if not raw_text.strip():
        return [], {"ok": False, "message": STATUS_MESSAGES["empty"], "path": path}

    reader = csv.reader(io.StringIO(raw_text))
    rows = [row for row in reader if any(cell.strip() for cell in row)]
    if not rows:
        return [], {"ok": False, "message": STATUS_MESSAGES["empty"], "path": path}

    # If the first row looks like a header, use DictReader.
    if _detect_header_row(rows[0]):
        try:
            dict_reader = csv.DictReader(io.StringIO(raw_text))
            records = [dict(row) for row in dict_reader if any(str(v).strip() for v in row.values())]
            if records:
                status["csv_rows"] = len(records)
                status["ok"] = True
                return records, status
        except Exception:
            pass

    # Fallback line-by-line parser for headerless or template CSV.
    records = []
    for row in rows:
        if not row:
            continue
        normalized = [cell.strip() for cell in row]
        record = _parse_position_row(normalized)
        if record:
            records.append(record)
    if not records:
        return [], {"ok": False, "message": STATUS_MESSAGES["empty"], "path": path}

    status["csv_rows"] = len(records)
    status["ok"] = True
    return records, status


def _parse_position_row(columns: List[str]) -> Dict[str, Any]:
    length = len(columns)
    if length < 3:
        return {}

    standard_fields = [
        "timestamp",
        "icao",
        "callsign",
        "squawk",
        "lat",
        "lon",
        "alt",
        "err",
        "n",
        "d",
        "receivers",
        "dof",
        "vrate"
    ]

    kalman_fields = [
        "timestamp",
        "icao",
        "callsign",
        "squawk",
        "lat",
        "lon",
        "alt",
        "err",
        "n",
        "d",
        "receivers",
        "dof",
        "klat",
        "klon",
        "kalt",
        "kheading",
        "kspeed",
        "vrate",
        "kerr"
    ]

    if length == len(standard_fields):
        return dict(zip(standard_fields, columns))
    if length == len(kalman_fields):
        return dict(zip(kalman_fields, columns))

    # If row has more than 12 columns, attempt to map first known positions and collapse the rest.
    fallback = {}
    for idx, name in enumerate(standard_fields):
        if idx < length:
            fallback[name] = columns[idx]
    if length > len(standard_fields):
        fallback["receivers"] = columns[10]
    return fallback


def load_csv_rows(path: str) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    return _load_csv_text(path)
