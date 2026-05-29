import json
from flask import Flask, jsonify, render_template, request
from werkzeug.middleware.proxy_fix import ProxyFix
from services.config_manager import load_config, save_config, DEFAULT_CONFIG
from services.data_store import get_status_data, get_config_with_status, get_stations, get_aircraft_summary, get_aircraft_detail

app = Flask(__name__, static_folder="static", template_folder="templates")
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
app.config["JSON_SORT_KEYS"] = False


def _api_ok(data):
    return jsonify({"ok": True, "data": data})


def _api_error(message, details=None):
    payload = {"ok": False, "error": message}
    if details is not None:
        payload["details"] = details
    return jsonify(payload), 400


@app.errorhandler(Exception)
def handle_exception(error):
    return _api_error("Lỗi máy chủ nội bộ", str(error))


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status", methods=["GET"])
def api_status():
    try:
        return _api_ok(get_status_data())
    except Exception as exc:
        return _api_error("Không thể đọc trạng thái dữ liệu", str(exc))


@app.route("/api/config", methods=["GET"])
def api_config_get():
    try:
        return _api_ok(get_config_with_status())
    except Exception as exc:
        return _api_error("Không thể đọc cấu hình", str(exc))


@app.route("/api/config", methods=["POST"])
def api_config_post():
    try:
        payload = request.get_json(force=True)
    except Exception:
        return _api_error("Dữ liệu gửi lên không hợp lệ", "Yêu cầu JSON hợp lệ")

    if not payload or not isinstance(payload, dict):
        return _api_error("Dữ liệu gửi lên không hợp lệ", "Yêu cầu JSON phải là object")

    config = load_config()
    paths = payload.get("paths") if isinstance(payload.get("paths"), dict) else None
    if paths is None:
        return _api_error("Dữ liệu gửi lên không hợp lệ", "Thiếu trường paths")

    config["paths"].update({k: str(v).strip() for k, v in paths.items() if k in config["paths"]})
    if "refresh_interval_seconds" in payload:
        try:
            config["refresh_interval_seconds"] = int(payload["refresh_interval_seconds"])
        except Exception:
            pass
    if "mode" in payload:
        config["mode"] = str(payload["mode"]).strip()

    try:
        saved = save_config(config)
        return _api_ok(saved)
    except Exception as exc:
        return _api_error("Không thể lưu cấu hình", str(exc))


@app.route("/api/stations", methods=["GET"])
def api_stations():
    try:
        return _api_ok(get_stations())
    except Exception as exc:
        return _api_error("Không thể đọc dữ liệu trạm", str(exc))


@app.route("/api/aircraft", methods=["GET"])
def api_aircraft():
    try:
        return _api_ok(get_aircraft_summary())
    except Exception as exc:
        return _api_error("Không thể đọc dữ liệu máy bay", str(exc))


@app.route("/api/aircraft/<icao>", methods=["GET"])
def api_aircraft_detail(icao):
    try:
        result = get_aircraft_detail(icao)
        if not result["detail"]:
            return _api_error("Không tìm thấy máy bay", f"ICAO {icao} không tồn tại trong positions.csv")
        return _api_ok(result)
    except Exception as exc:
        return _api_error("Không thể đọc chi tiết máy bay", str(exc))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
