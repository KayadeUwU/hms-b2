# hms-b2 – Website tra cứu khả năng đáp ứng phòng (bước B2)

Cài đặt theo Chương 5–7 của báo cáo: 3 phần Giao diện – Xử lý – Dữ liệu, 4 API (Bảng 7.4), CSDL 3 bảng (Mục 6.3).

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

Muốn xem ca nhận vượt (R05), chạy thêm `db/seed_r05.sql` sau `seed.sql`.

## Kiểm thử

```
pytest -v
```

Các ca kiểm thử bám Bảng 2.3 (PB01–PB06), tự tạo CSDL tạm từ `db/*.sql`, không đụng `hotel.db`.

## Thử nhanh

DK, nhận 10/12/2026, trả 13/12/2026, cần 3 phòng → đêm 10, 11, 12/12 còn 5, 1, 40 phòng; KHÔNG ĐỦ PHÒNG, đáp ứng 1/3.
