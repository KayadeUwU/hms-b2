"""Phần Dữ liệu: kết nối chỉ đọc và 2 câu truy vấn ở Mục 6.4."""
import sqlite3

import config


class DbError(Exception):
    """Lỗi kết nối hoặc truy vấn CSDL; app.py đổi thành mã 503."""


# Mục 6.4.1
SQL_ROOM_TYPE = """
SELECT roomTypeId, roomTypeName, totalRooms
FROM RoomType
WHERE roomTypeId = :roomTypeId;
"""

# Mục 6.4.2
SQL_RESERVATIONS = """
SELECT r.reservationId, r.checkInDate,
       r.checkOutDate, rd.quantity
FROM Reservation AS r
JOIN ReservationDetail AS rd
  ON rd.reservationId = r.reservationId
WHERE rd.roomTypeId = :roomTypeId
  AND r.status = 'CONFIRMED'
  AND r.checkInDate < :checkOutDate
  AND r.checkOutDate > :checkInDate
ORDER BY r.checkInDate, r.reservationId;
"""

SQL_ALL_ROOM_TYPES = """
SELECT roomTypeId, roomTypeName, totalRooms
FROM RoomType
ORDER BY roomTypeId;
"""


def open_read_only():
    # mode=ro: kết nối chỉ đọc, mọi lệnh ghi đều bị từ chối (NFR4)
    conn = sqlite3.connect(f"file:{config.DB_PATH}?mode=ro", uri=True,
                           isolation_level=None)
    conn.row_factory = sqlite3.Row
    return conn


def get_room_types():
    try:
        conn = open_read_only()
    except sqlite3.Error as e:
        raise DbError("Không mở được CSDL") from e
    try:
        rows = conn.execute(SQL_ALL_ROOM_TYPES).fetchall()
        return [dict(r) for r in rows]
    except sqlite3.Error as e:
        raise DbError("Không đọc được danh mục loại phòng") from e
    finally:
        conn.close()


def read_snapshot(room_type_id, check_in, check_out):
    try:
        conn = open_read_only()
    except sqlite3.Error as e:
        raise DbError("Không mở được CSDL") from e
    params = {"roomTypeId": room_type_id,
              "checkInDate": check_in.isoformat(),
              "checkOutDate": check_out.isoformat()}
    try:
        conn.execute("BEGIN")  # hai câu SELECT dùng chung một snapshot (NFR3)
        room_type = conn.execute(SQL_ROOM_TYPE, params).fetchone()
        reservations = conn.execute(SQL_RESERVATIONS, params).fetchall()
        conn.execute("COMMIT")
        return (dict(room_type) if room_type else None,
                [dict(r) for r in reservations])
    except sqlite3.Error as e:
        raise DbError("Không đọc được dữ liệu đặt phòng") from e
    finally:
        conn.close()
