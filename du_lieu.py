"""Phần Dữ liệu: kết nối chỉ đọc và các câu truy vấn ở Mục 6.3."""
import sqlite3
import unicodedata
from datetime import date

import config


class DbError(Exception):
    """Lỗi kết nối hoặc truy vấn CSDL; app.py đổi thành mã 503."""


def fold_text(value):
    """Chữ thường, bỏ dấu tiếng Việt: 'Đoàn' -> 'doan'.
    LOWER() của SQLite chỉ đổi chữ ASCII nên không dùng được cho tiếng Việt."""
    if value is None:
        return ""
    text = unicodedata.normalize("NFD", str(value).replace("Đ", "D").replace("đ", "d"))
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn").casefold()


# Mục 6.3.1: danh sách yêu cầu chờ kiểm tra, tìm theo mã hoặc tên khách
SQL_PENDING_REQUESTS = """
SELECT r.reservationId, r.guestName, r.source,
       r.checkInDate, r.arrivalTime, r.checkOutDate,
       rd.roomTypeId, rd.quantity
FROM Reservation AS r
JOIN ReservationDetail AS rd
  ON rd.reservationId = r.reservationId
WHERE r.status = 'PENDING'
  AND (:q = ''
       OR fold_text(r.reservationId) LIKE '%' || :q || '%'
       OR fold_text(r.guestName) LIKE '%' || :q || '%')
ORDER BY r.checkInDate, r.arrivalTime, r.reservationId, rd.roomTypeId;
"""

# Mục 6.3.2 (1): thông tin chung của yêu cầu
SQL_REQUEST = """
SELECT reservationId, guestName, source,
       checkInDate, arrivalTime, checkOutDate, status
FROM Reservation
WHERE reservationId = :requestId;
"""

# Mục 6.3.2 (2): các loại phòng yêu cầu kèm tổng số phòng
SQL_REQUEST_ITEMS = """
SELECT rd.roomTypeId, rt.roomTypeName, rt.totalRooms,
       rd.quantity AS requestedRooms
FROM ReservationDetail AS rd
LEFT JOIN RoomType AS rt
  ON rt.roomTypeId = rd.roomTypeId
WHERE rd.reservationId = :requestId
ORDER BY rd.roomTypeId;
"""

# Mục 6.3.2 (3): lượt đặt CONFIRMED giao kỳ, cho các loại phòng của yêu cầu
SQL_OVERLAPPING = """
SELECT rd.roomTypeId, r.reservationId,
       r.checkInDate, r.checkOutDate, rd.quantity
FROM Reservation AS r
JOIN ReservationDetail AS rd
  ON rd.reservationId = r.reservationId
WHERE r.status = 'CONFIRMED'
  AND r.checkInDate < :checkOutDate
  AND r.checkOutDate > :checkInDate
  AND rd.roomTypeId IN (SELECT roomTypeId
                        FROM ReservationDetail
                        WHERE reservationId = :requestId)
ORDER BY rd.roomTypeId, r.checkInDate, r.reservationId;
"""


def open_read_only():
    # mode=ro: kết nối chỉ đọc, mọi lệnh ghi đều bị từ chối (NFR4)
    conn = sqlite3.connect(f"file:{config.DB_PATH}?mode=ro", uri=True,
                           isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.create_function("fold_text", 1, fold_text, deterministic=True)
    return conn


def list_pending_requests(query=""):
    try:
        conn = open_read_only()
    except sqlite3.Error as e:
        raise DbError("Không mở được CSDL") from e
    try:
        rows = conn.execute(SQL_PENDING_REQUESTS, {"q": fold_text(query.strip())}).fetchall()
    except sqlite3.Error as e:
        raise DbError("Không đọc được danh sách yêu cầu") from e
    finally:
        conn.close()

    requests = {}
    for row in rows:  # gộp các dòng chi tiết của cùng một yêu cầu
        req = requests.setdefault(row["reservationId"], {
            "requestId": row["reservationId"], "guestName": row["guestName"],
            "source": row["source"], "checkInDate": row["checkInDate"],
            "arrivalTime": row["arrivalTime"], "checkOutDate": row["checkOutDate"],
            "nights": (date.fromisoformat(row["checkOutDate"])
                       - date.fromisoformat(row["checkInDate"])).days,
            "items": []})
        req["items"].append({"roomTypeId": row["roomTypeId"],
                             "requestedRooms": row["quantity"]})
    return list(requests.values())


def read_request_snapshot(request_id):
    """Trả (yêu cầu hoặc None, các loại phòng yêu cầu, các lượt đặt giao kỳ)."""
    try:
        conn = open_read_only()
    except sqlite3.Error as e:
        raise DbError("Không mở được CSDL") from e
    try:
        conn.execute("BEGIN")  # ba câu SELECT dùng chung một snapshot (NFR3)
        request = conn.execute(SQL_REQUEST, {"requestId": request_id}).fetchone()
        if request is None:
            conn.execute("COMMIT")
            return None, [], []
        params = {"requestId": request_id,
                  "checkInDate": request["checkInDate"],
                  "checkOutDate": request["checkOutDate"]}
        items = conn.execute(SQL_REQUEST_ITEMS, params).fetchall()
        reservations = conn.execute(SQL_OVERLAPPING, params).fetchall()
        conn.execute("COMMIT")
        return dict(request), [dict(r) for r in items], [dict(r) for r in reservations]
    except sqlite3.Error as e:
        raise DbError("Không đọc được dữ liệu đặt phòng") from e
    finally:
        conn.close()
