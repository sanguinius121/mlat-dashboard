from datetime import datetime, timezone
from typing import Any, Dict, List

from .config_manager import load_config
from .file_reader import load_csv_rows, load_json_file, _path_status
from .parsers import parse_aircraft_rows, parse_stations, aircraft_detail, _extract_rows_from_json


def _normalize_path(path: str) -> str:
    return path or ""


def get_file_statuses(config: Dict[str, Any]) -> Dict[str, Any]:
    paths = config.get("paths", {})
    statuses = {}
    for key in ["positions_csv", "sync_json", "clients_json", "aircraft_json"]:
        path = _normalize_path(paths.get(key, ""))
        loaded, status = load_json_file(path) if key.endswith("json") else load_csv_rows(path)
        statuses[key] = status
    return statuses


def get_config_with_status() -> Dict[str, Any]:
    config = load_config()
    statuses = get_file_statuses(config)
    return {"config": config, "status": statuses}


def get_status_data() -> Dict[str, Any]:
    config = load_config()
    statuses = get_file_statuses(config)
    return {
        "config": config,
        "status": statuses,
        "last_update": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    }


def get_stations() -> Dict[str, Any]:
    config = load_config()
    clients_data, clients_status = load_json_file(config["paths"].get("clients_json", ""))
    sync_data, sync_status = load_json_file(config["paths"].get("sync_json", ""))
    stations, warnings = parse_stations(clients_data, sync_data)
    return {
        "stations": stations,
        "warnings": warnings,
        "clients_status": clients_status,
        "sync_status": sync_status
    }


def get_aircraft_summary() -> Dict[str, Any]:
    config = load_config()
    rows, csv_status = load_csv_rows(config["paths"].get("positions_csv", ""))
    aircraft_json_data, aircraft_json_status = load_json_file(config["paths"].get("aircraft_json", ""))

    if rows:
        aircraft_list, warnings = parse_aircraft_rows(rows)
    else:
        fallback_rows = _extract_rows_from_json(aircraft_json_data)
        aircraft_list, warnings = parse_aircraft_rows(fallback_rows)
        if fallback_rows:
            warnings.append("Không có positions.csv, sử dụng dữ liệu aircraft.json thay thế")

    return {
        "aircraft": aircraft_list,
        "warnings": warnings,
        "csv_status": csv_status,
        "aircraft_json_status": aircraft_json_status
    }


def get_aircraft_detail(icao: str) -> Dict[str, Any]:
    config = load_config()
    rows, csv_status = load_csv_rows(config["paths"].get("positions_csv", ""))
    detail, warnings = aircraft_detail(icao, rows)

    if detail is None:
        aircraft_json_data, aircraft_json_status = load_json_file(config["paths"].get("aircraft_json", ""))
        fallback_rows = _extract_rows_from_json(aircraft_json_data)
        detail, fallback_warnings = aircraft_detail(icao, fallback_rows)
        warnings.extend(fallback_warnings)
        if detail is not None:
            warnings.append("Không có positions.csv, sử dụng dữ liệu aircraft.json để lấy chi tiết")
    else:
        aircraft_json_status = None

    return {
        "detail": detail,
        "warnings": warnings,
        "csv_status": csv_status,
        "aircraft_json_status": aircraft_json_status
    }
