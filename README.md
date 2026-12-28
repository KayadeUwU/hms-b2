# hms-b2 – Website kiểm tra khả năng đáp ứng yêu cầu đặt phòng (bước B2)

Nhân viên không nhập tay: website đọc các yêu cầu đặt phòng mà bước B1 đã ghi vào CSDL (Reservation có status = PENDING), nhân viên chọn một yêu cầu và xem kết quả đủ hay không đủ phòng theo từng loại phòng, từng đêm. Website chỉ đọc CSDL.

Cấu trúc 3 phần Giao diện – Xử lý – Dữ liệu, 4 API (Bảng 6.9), CSDL 3 bảng (Mục 6.2).

## Chạy trên Windows (cmd)

```
cd hms-b2
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
sqlite3 hotel.db ".read db/schema.sql" ".read db/seed.sql"
set HMS_SECRET_KEY=mot-chuoi-bi-mat-bat-ky
flask --app app run
```

Nếu máy chưa có `sqlite3.exe`, thay dòng tạo CSDL bằng:

```
python -c "import sqlite3;c=sqlite3.connect('hotel.db');c.executescript(open('db/schema.sql',encoding='utf-8').read()+open('db/seed.sql',encoding='utf-8').read())"
```

Mở http://127.0.0.1:5000. Tài khoản mẫu: `nhanvien` / `nhanvien@123` hoặc `letan@123` cho `letan`.

Phiên đăng nhập hết hạn sau 8 giờ (`SESSION_HOURS` trong `config.py`); hết phiên thì website quay về trang đăng nhập kèm thông báo. Khi triển khai qua HTTPS, đặt thêm `set HMS_COOKIE_SECURE=1` để cookie phiên chỉ gửi qua HTTPS.

Dữ liệu mẫu có 3 yêu cầu chờ kiểm tra REQ-001, REQ-002, REQ-003 và REQ-004 đã hủy. Muốn xem ca nhận vượt (R05), chạy thêm `db/seed_r05.sql` sau `seed.sql`.

## Kiểm thử

```
pytest -v
```

Các ca kiểm thử bám Bảng 4.6 (PB01–PB06), tự tạo CSDL tạm từ `db/*.sql`, không đụng `hotel.db`.

## Thử nhanh

- REQ-001 (3 DK + 2 DT, 10–13/12/2026) → KHÔNG ĐỦ PHÒNG: DK còn 5, 1, 40; DT còn 12, 15, 30.
- REQ-002 (1 DK) → ĐỦ PHÒNG.
- Mở `http://127.0.0.1:5000/#REQ-999` → lỗi 404; `#REQ-004` → lỗi 409.
