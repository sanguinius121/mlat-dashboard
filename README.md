# Bảng điều khiển MLAT

Ứng dụng web giám sát trạng thái trạm MLAT và kết quả đa phương vị (multilateration) cho máy bay.

## Cấu trúc thư mục

- `app.py` - Flask backend chính
- `config.json` - cấu hình đường dẫn file dữ liệu
- `requirements.txt` - danh sách phụ thuộc Python
- `mlat-dashboard.service` - file systemd mẫu để chạy dịch vụ
- `services/` - các module đọc và phân tích dữ liệu
- `templates/` - template HTML của giao diện
- `static/css/style.css` - CSS giao diện
- `static/js/app.js` - JavaScript frontend

## Cài đặt

Mở terminal ở thư mục dự án:

```bash
cd /home/mlatserver/mlat-dashboard
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Cách chạy thủ công

```bash
source .venv/bin/activate
python app.py
```

Sau khi chạy, truy cập:

```
http://localhost:8080
```

## Cấu hình đường dẫn dữ liệu

Mở `config.json` và cập nhật đường dẫn nếu cần.

Mẫu cấu hình mặc định:

```json
{
  "mode": "local",
  "refresh_interval_seconds": 3,
  "paths": {
    "positions_csv": "/home/mlatserver/mlatserver-dir/mlat-server/workdir/positions.csv",
    "sync_json": "/home/mlatserver/mlatserver-dir/mlat-server/workdir/sync.json",
    "clients_json": "/home/mlatserver/mlatserver-dir/mlat-server/workdir/clients.json",
    "aircraft_json": "/home/mlatserver/mlatserver-dir/mlat-server/workdir/aircraft.json"
  }
}
```

Bạn cũng có thể chỉnh đường dẫn trực tiếp từ giao diện `Cấu hình nguồn dữ liệu`.

## Kích hoạt systemd service

```bash
sudo cp mlat-dashboard.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable mlat-dashboard.service
sudo systemctl start mlat-dashboard.service
sudo systemctl status mlat-dashboard.service
```

Xem log:

```bash
journalctl -u mlat-dashboard.service -f
```

## API endpoints

- `GET /` - trang dashboard
- `GET /api/status` - trạng thái hệ thống và cấu hình hiện tại
- `GET /api/config` - đọc cấu hình và kiểm tra file
- `POST /api/config` - lưu cấu hình mới
- `GET /api/stations` - danh sách trạm thu
- `GET /api/aircraft` - danh sách máy bay từ `positions.csv`
- `GET /api/aircraft/<icao>` - chi tiết và quỹ đạo cho một máy bay

## Giả định dữ liệu đầu vào

- `positions.csv` có thể là CSV có header hoặc không có header.
- Ứng dụng cố gắng nhận diện các trường phổ biến như `icao`, `timestamp`, `lat`, `lon`, `altitude`, `callsign`, `squawk`, `receivers`.
- `clients.json` và `sync.json` có thể là object hoặc list. Ứng dụng sẽ tìm các trường gần giống như `user`, `station`, `sync_interest`, `mlat_interest`.
- Nếu file thiếu, không đọc được, hoặc JSON sai định dạng, ứng dụng vẫn hoạt động và hiển thị thông báo lỗi rõ ràng.

## Lưu ý

- Không lưu mật khẩu hoặc thông tin nhạy cảm trong source code.
- Ứng dụng hiện chạy cục bộ trên cùng máy với MLAT server và đọc file trực tiếp từ filesystem.
# mlat-dashboard
