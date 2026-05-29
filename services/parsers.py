import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

STATION_FIELD_CANDIDATES = {
    "station_id": ["id", "user", "uuid", "client_id", "station", "receiver", "name"],
    "station_name": ["name", "station", "receiver", "user", "client_id", "uuid"],
    "online": ["online", "connected", "is_online", "status"],
    "last_seen": ["last_seen", "seen", "last_update", "last_updated", "updated", "time", "timestamp"],
    "sync_interest": ["sync_interest", "sync", "syncs", "sync_interests", "sync_interest_list", "sync_list"],
    "mlat_interest": ["mlat_interest", "mlat", "mlats", "mlat_interests", "mlat_interest_list", "mlat_list"]
}

AIRCRAFT_FIELD_CANDIDATES = {
    "icao": ["icao", "hex", "address", "aircraft", "aircraft_id"],
    "timestamp": ["timestamp", "time", "last_seen", "seen", "date_time", "rcv_time", "rcv_date"],
    "latitude": ["lat", "latitude"],
    "longitude": ["lon", "lng", "longitude"],
    "altitude": ["altitude", "alt", "baro_altitude", "geo_altitude"],
    "position_error": ["err", "position_error", "error", "ecef_error", "position_error_m"],
    "callsign": ["callsign", "flight"],
    "squawk": ["squawk"],
    "stations": ["stations", "receivers", "clients", "receiver_ids", "used_stations"]
}


def _get_value(item: Any, candidates: List[str]) -> Any:
    if item is None:
        return None
    if isinstance(item, dict):
        lower_map = {k.lower(): v for k, v in item.items() if isinstance(k, str)}
        for candidate in candidates:
            key = candidate.lower()
            if key in lower_map:
                return lower_map[key]
    return None


def _bool_value(value: Any) -> Optional[bool]:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"true", "yes", "online", "connected", "1"}:
        return True
    if text in {"false", "no", "offline", "0"}:
        return False
    return None


def _parse_list(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value).strip()
    if not text:
        return []
    parts = re.split(r"[;,]+", text)
    return [part.strip() for part in parts if part.strip()]


def _normalize_icao(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, int):
        try:
            return format(value, "X").zfill(6)
        except Exception:
            return None
    text = str(value).strip()
    if not text:
        return None
    text = text.lower().replace("0x", "")
    text = re.sub(r"[^0-9a-f]", "", text)
    if not text:
        return None
    return text.upper().zfill(6)


def _extract_rows_from_json(value: Any) -> List[Dict[str, Any]]:
    if isinstance(value, dict):
        return [item for item in value.values() if isinstance(item, dict)]
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    return []


def _parse_timestamp(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(float(value), tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            return None
    text = str(value).strip()
    if not text:
        return None
    if re.fullmatch(r"\d+", text) or re.fullmatch(r"\d+\.\d+", text):
        try:
            return datetime.fromtimestamp(float(text), tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            pass
    for fmt in [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y/%m/%d %H:%M:%S",
        "%d/%m/%Y %H:%M:%S",
        "%Y-%m-%d",
        "%d/%m/%Y"
    ]:
        try:
            return datetime.strptime(text, fmt).replace(tzinfo=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            continue
    try:
        return datetime.fromisoformat(text).astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return None


def _safe_float(value: Any) -> Optional[float]:
    if value is None:
        return None
    try:
        return float(str(value).strip())
    except Exception:
        return None


def _safe_int(value: Any) -> Optional[int]:
    if value is None:
        return None
    try:
        return int(float(str(value).strip()))
    except Exception:
        return None


def _get_first_field(item: Any, candidates: List[str]) -> Any:
    if isinstance(item, dict):
        for candidate in candidates:
            value = _get_value(item, [candidate])
            if value is not None and str(value).strip() != "":
                return value
    return None


def _map_station_record(source: Any, fallback_name: Optional[str] = None, fallback_id: Optional[str] = None) -> Dict[str, Any]:
    if not isinstance(source, dict):
        source = {}

    station_id = _get_first_field(source, STATION_FIELD_CANDIDATES["station_id"]) or fallback_id
    station_name = _get_first_field(source, STATION_FIELD_CANDIDATES["station_name"]) or fallback_name or station_id
    online = _bool_value(_get_first_field(source, STATION_FIELD_CANDIDATES["online"]))
    last_seen = _parse_timestamp(_get_first_field(source, STATION_FIELD_CANDIDATES["last_seen"]))
    sync_interest = _parse_list(_get_first_field(source, STATION_FIELD_CANDIDATES["sync_interest"]))
    mlat_interest = _parse_list(_get_first_field(source, STATION_FIELD_CANDIDATES["mlat_interest"]))

    return {
        "station_id": station_id or "N/A",
        "station_name": station_name or "N/A",
        "online": online,
        "last_seen": last_seen or "N/A",
        "sync_interest": sync_interest,
        "mlat_interest": mlat_interest,
        "raw": source
    }


def parse_stations(clients_data: Any, sync_data: Any) -> Tuple[List[Dict[str, Any]], List[str]]:
    warnings: List[str] = []
    station_map: Dict[str, Dict[str, Any]] = {}

    def merge_fields(entry: Dict[str, Any], new_values: Dict[str, Any]) -> None:
        for key, value in new_values.items():
            if key == "raw":
                continue
            if entry.get(key) in (None, "N/A", []) and value not in (None, "", []) :
                entry[key] = value

    # Process clients.json first, because it is the active online source.
    if isinstance(clients_data, dict):
        for key, body in clients_data.items():
            record = _map_station_record(body, fallback_name=str(key), fallback_id=str(key))
            if record["online"] is None:
                record["online"] = True
            record["source"] = "clients"
            station_map[str(key)] = record
    elif isinstance(clients_data, list):
        for body in clients_data:
            if not isinstance(body, dict):
                continue
            station_id = _get_first_field(body, STATION_FIELD_CANDIDATES["station_id"])
            station_name = _get_first_field(body, STATION_FIELD_CANDIDATES["station_name"])
            key = station_id or station_name or str(len(station_map) + 1)
            record = _map_station_record(body, fallback_name=station_name, fallback_id=station_id)
            if record["online"] is None:
                record["online"] = True
            record["source"] = "clients"
            station_map[str(key)] = record
    elif clients_data is not None:
        warnings.append("clients.json không có cấu trúc mong đợi")

    # Process sync.json and merge offline or additional values.
    if isinstance(sync_data, dict):
        for key, body in sync_data.items():
            key_str = str(key)
            if key_str in station_map:
                merge_fields(station_map[key_str], _map_station_record(body, fallback_name=key_str, fallback_id=key_str))
                station_map[key_str]["source"] = "clients+sync"
            else:
                record = _map_station_record(body, fallback_name=key_str, fallback_id=key_str)
                if record["online"] is None:
                    record["online"] = False
                record["source"] = "sync"
                station_map[key_str] = record
    elif isinstance(sync_data, list):
        for body in sync_data:
            if not isinstance(body, dict):
                continue
            station_id = _get_first_field(body, STATION_FIELD_CANDIDATES["station_id"])
            station_name = _get_first_field(body, STATION_FIELD_CANDIDATES["station_name"])
            key = station_id or station_name or str(len(station_map) + 1)
            if key in station_map:
                merge_fields(station_map[key], _map_station_record(body, fallback_name=station_name, fallback_id=station_id))
                station_map[key]["source"] = "clients+sync"
            else:
                record = _map_station_record(body, fallback_name=station_name, fallback_id=station_id)
                if record["online"] is None:
                    record["online"] = False
                record["source"] = "sync"
                station_map[key] = record
    elif sync_data is not None:
        warnings.append("sync.json không có cấu trúc mong đợi")

    stations = []
    for record in station_map.values():
        if record["sync_interest"] == []:
            record["sync_interest_text"] = "N/A"
        else:
            record["sync_interest_text"] = ", ".join(record["sync_interest"])
        if record["mlat_interest"] == []:
            record["mlat_interest_text"] = "N/A"
        else:
            record["mlat_interest_text"] = ", ".join(record["mlat_interest"])
        record["sync_interest_count"] = len(record["sync_interest"])
        record["mlat_interest_count"] = len(record["mlat_interest"])
        stations.append(record)

    stations.sort(key=lambda item: (
        0 if item["online"] else 1,
        item["last_seen"] if item["last_seen"] not in (None, "N/A") else "",
        item["station_name"]
    ), reverse=True)
    return stations, warnings


def _find_column(row: Dict[str, Any], candidates: List[str]) -> Any:
    lower_row = {k.lower(): v for k, v in row.items() if isinstance(k, str)}
    for candidate in candidates:
        value = lower_row.get(candidate.lower())
        if value is not None and str(value).strip() != "":
            return value
    return None


def _feet_to_meters(value: Any) -> Any:
    if value is None:
        return None
    try:
        return float(value) * 0.3048
    except (TypeError, ValueError):
        return None


def parse_aircraft_rows(rows: Any) -> Tuple[List[Dict[str, Any]], List[str]]:
    warnings: List[str] = []
    aircraft_groups: Dict[str, Dict[str, Any]] = {}

    if isinstance(rows, dict):
        rows = _extract_rows_from_json(rows)
    elif not isinstance(rows, list):
        rows = []

    for row in rows:
        if not isinstance(row, dict):
            continue

        icao_raw = _find_column(row, AIRCRAFT_FIELD_CANDIDATES["icao"])
        icao = _normalize_icao(icao_raw)
        if not icao:
            continue

        timestamp = _parse_timestamp(_find_column(row, AIRCRAFT_FIELD_CANDIDATES["timestamp"]))
        latitude = _safe_float(_find_column(row, AIRCRAFT_FIELD_CANDIDATES["latitude"]))
        longitude = _safe_float(_find_column(row, AIRCRAFT_FIELD_CANDIDATES["longitude"]))
        altitude = _find_column(row, AIRCRAFT_FIELD_CANDIDATES["altitude"])
        if altitude is not None:
            altitude = _feet_to_meters(_safe_float(altitude))
        position_error = _find_column(row, AIRCRAFT_FIELD_CANDIDATES["position_error"])
        if position_error is not None:
            position_error = _safe_float(position_error)
        callsign = str(_find_column(row, AIRCRAFT_FIELD_CANDIDATES["callsign"]) or "").strip() or "N/A"
        squawk = str(_find_column(row, AIRCRAFT_FIELD_CANDIDATES["squawk"]) or "").strip() or "N/A"
        stations = _parse_list(_find_column(row, AIRCRAFT_FIELD_CANDIDATES["stations"]))

        if icao not in aircraft_groups:
            aircraft_groups[icao] = {
                "icao": icao,
                "latest_timestamp": timestamp or "N/A",
                "callsign": callsign,
                "squawk": squawk,
                "last_latitude": latitude,
                "last_longitude": longitude,
                "last_altitude": altitude,
                "last_position_error": position_error,
                "point_count": 0,
                "stations": set(stations),
                "trajectory": []
            }

        group = aircraft_groups[icao]
        if stations:
            group["stations"].update(stations)

        if timestamp and (group["latest_timestamp"] == "N/A" or timestamp > group["latest_timestamp"]):
            group["latest_timestamp"] = timestamp
            group["callsign"] = callsign or group["callsign"]
            group["squawk"] = squawk or group["squawk"]
            if latitude is not None:
                group["last_latitude"] = latitude
            if longitude is not None:
                group["last_longitude"] = longitude
            if altitude is not None:
                group["last_altitude"] = altitude
            if position_error is not None:
                group["last_position_error"] = position_error

        point = {
            "timestamp": timestamp or "N/A",
            "latitude": latitude,
            "longitude": longitude,
            "altitude": altitude if altitude is not None else "N/A",
            "position_error": position_error if position_error is not None else "N/A",
            "callsign": callsign,
            "squawk": squawk,
            "stations": stations
        }
        group["trajectory"].append(point)
        group["point_count"] += 1

    aircraft_list = []
    for group in aircraft_groups.values():
        aircraft_list.append({
            "icao": group["icao"],
            "latest_timestamp": group["latest_timestamp"],
            "callsign": group["callsign"],
            "squawk": group["squawk"],
            "last_latitude": group["last_latitude"] if group["last_latitude"] is not None else "N/A",
            "last_longitude": group["last_longitude"] if group["last_longitude"] is not None else "N/A",
            "last_altitude": group["last_altitude"] if group["last_altitude"] is not None else "N/A",
            "last_position_error": group["last_position_error"] if group["last_position_error"] is not None else "N/A",
            "point_count": group["point_count"],
            "station_count": len(group["stations"]),
            "stations": sorted(group["stations"]),
            "trajectory": sorted(group["trajectory"], key=lambda item: item["timestamp"] if item["timestamp"] != "N/A" else "")
        })

    aircraft_list.sort(key=lambda item: item["latest_timestamp"], reverse=True)
    return aircraft_list, warnings


def aircraft_detail(icao: str, rows: List[Dict[str, Any]]) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    aircraft_list, warnings = parse_aircraft_rows(rows)
    icao_normalized = _normalize_icao(icao)
    if not icao_normalized:
        return None, warnings
    for entry in aircraft_list:
        if entry["icao"] == icao_normalized:
            detail = {
                "icao": entry["icao"],
                "latest_timestamp": entry["latest_timestamp"],
                "callsign": entry["callsign"],
                "squawk": entry["squawk"],
                "last_latitude": entry["last_latitude"],
                "last_longitude": entry["last_longitude"],
                "last_altitude": entry["last_altitude"],
                "last_position_error": entry["last_position_error"],
                "point_count": entry["point_count"],
                "stations": entry["stations"],
                "trajectory": entry["trajectory"]
            }
            return detail, warnings
    return None, warnings
