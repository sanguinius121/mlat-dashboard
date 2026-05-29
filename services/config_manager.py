import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_FILE = BASE_DIR / "config.json"

DEFAULT_CONFIG = {
    "mode": "local",
    "refresh_interval_seconds": 3,
    "paths": {
        "positions_csv": "/home/mlatserver/mlatserver-dir/mlat-server/workdir/positions.csv",
        "sync_json": "/home/mlatserver/mlatserver-dir/mlat-server/workdir/sync.json",
        "clients_json": "/home/mlatserver/mlatserver-dir/mlat-server/workdir/clients.json",
        "aircraft_json": "/home/mlatserver/mlatserver-dir/mlat-server/workdir/aircraft.json"
    }
}


def load_config():
    if not CONFIG_FILE.exists():
        return DEFAULT_CONFIG.copy()

    try:
        with CONFIG_FILE.open("r", encoding="utf-8") as f:
            config_data = json.load(f)
    except Exception:
        return DEFAULT_CONFIG.copy()

    if not isinstance(config_data, dict):
        return DEFAULT_CONFIG.copy()

    merged = DEFAULT_CONFIG.copy()
    for key in ["mode", "refresh_interval_seconds", "paths"]:
        if key in config_data:
            if key == "paths" and isinstance(config_data["paths"], dict):
                merged["paths"].update(config_data["paths"])
            elif key != "paths":
                merged[key] = config_data[key]

    return merged


def save_config(config_data):
    config_data = config_data.copy()
    config_data["paths"] = config_data.get("paths", {}).copy()
    with CONFIG_FILE.open("w", encoding="utf-8") as f:
        json.dump(config_data, f, indent=2, ensure_ascii=False)
    return load_config()
