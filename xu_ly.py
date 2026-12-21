"""Phần Xử lý: kiểm tra đầu vào, tính phòng trống từng đêm, kết luận (Mục 7.2)."""
import re
from datetime import date, datetime, timedelta

import du_lieu

MSG = {
    "roomTypeId_missing": "Vui lòng chọn loại phòng.",
    "roomTypeId_unknown": "Loại phòng không tồn tại, vui lòng chọn lại.",
    "checkInDate": "Vui lòng nhập ngày nhận phòng hợp lệ.",
    "checkOutDate_invalid": "Vui lòng nhập ngày trả phòng hợp lệ.",
    "checkOutDate_order": "Ngày trả phòng phải sau ngày nhận phòng.",
    "requestedRooms": "Số phòng cần phải là số nguyên lớn hơn 0.",
}

DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class InputError(Exception):
    """Dữ liệu tra cứu sai; fields = {tên trường: thông báo} (Bảng 7.3)."""

    def __init__(self, fields):
        super().__init__("Dữ liệu tra cứu chưa hợp lệ.")
        self.fields = fields


def parse_date(value):
    if not isinstance(value, str) or not DATE_PATTERN.match(value):
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:  # ví dụ 2026-02-30 không phải ngày có thật
        return None


def validate_request(data):
    """Trả (yêu cầu hợp lệ, lỗi theo trường). Không kiểm tra thêm ngoài Bảng 3.1."""
    if not isinstance(data, dict):
        data = {}
    errors = {}

    room_type_id = data.get("roomTypeId")
    if not isinstance(room_type_id, str) or not room_type_id.strip():
        errors["roomTypeId"] = MSG["roomTypeId_missing"]
    else:
        room_type_id = room_type_id.strip()

    check_in = parse_date(data.get("checkInDate"))
    if check_in is None:
        errors["checkInDate"] = MSG["checkInDate"]

    check_out = parse_date(data.get("checkOutDate"))
    if check_out is None:
        errors["checkOutDate"] = MSG["checkOutDate_invalid"]
    elif check_in is not None and check_out <= check_in:
        errors["checkOutDate"] = MSG["checkOutDate_order"]

    requested = data.get("requestedRooms")
    # bool là lớp con của int nên phải loại riêng
    if isinstance(requested, bool) or not isinstance(requested, int) or requested < 1:
        errors["requestedRooms"] = MSG["requestedRooms"]

    if errors:
        return None, errors
    return {"roomTypeId": room_type_id, "checkInDate": check_in,
            "checkOutDate": check_out, "requestedRooms": requested}, {}


def count_available_by_night(total, reservations, check_in, check_out):
    nights = []
    d = check_in
    while d < check_out:  # ngày trả không tính là một đêm
        day = d.isoformat()
        booked = sum(r["quantity"] for r in reservations
                     if r["checkInDate"] <= day < r["checkOutDate"])
        nights.append({"date": day, "booked": booked,
                       "available": max(0, total - booked),  # nhận vượt → 0
                       "overbooked": booked > total})
        d += timedelta(days=1)
    return nights


def evaluate(nights, requested):
    min_available = min(n["available"] for n in nights)
    return min_available, min_available >= requested


def search_availability(request):
    """Tiền điều kiện: đã đăng nhập, request đã qua validate_request.
    Hậu điều kiện: mỗi đêm một dòng, available ≥ 0, CSDL không đổi.
    Lỗi CSDL: để DbError đi lên cho app.py trả 503."""
    room_type, reservations = du_lieu.read_snapshot(
        request["roomTypeId"], request["checkInDate"], request["checkOutDate"])
    if room_type is None:
        raise InputError({"roomTypeId": MSG["roomTypeId_unknown"]})

    nights = count_available_by_night(room_type["totalRooms"], reservations,
                                      request["checkInDate"], request["checkOutDate"])
    min_available, is_enough = evaluate(nights, request["requestedRooms"])
    return {
        "roomTypeId": room_type["roomTypeId"],
        "roomTypeName": room_type["roomTypeName"],
        "totalRooms": room_type["totalRooms"],
        "checkInDate": request["checkInDate"].isoformat(),
        "checkOutDate": request["checkOutDate"].isoformat(),
        "requestedRooms": request["requestedRooms"],
        "nights": nights,
        "minAvailable": min_available,
        "isEnough": is_enough,
    }
