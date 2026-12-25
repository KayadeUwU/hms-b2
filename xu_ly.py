"""Phần Xử lý: kiểm tra yêu cầu, tính phòng trống từng đêm, kết luận (Mục 8.2)."""
from datetime import date, datetime, timedelta

import config
import du_lieu

READ_ONLY_NOTICE = ("Dữ liệu chỉ đọc từ CSDL tại thời điểm kiểm tra. "
                    "Số phòng trống chưa trừ phòng bảo trì và allotment. "
                    "Hệ thống không giữ phòng hoặc xác nhận đặt phòng.")


class RequestError(Exception):
    """Yêu cầu không kiểm tra được; app.py trả mã HTTP theo status (Bảng 8.3)."""

    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


NOT_FOUND = (404, "REQUEST_NOT_FOUND", "Không tìm thấy yêu cầu đặt phòng.")
BAD_STATE = (409, "INVALID_REQUEST_STATE", "Yêu cầu này không còn ở trạng thái chờ kiểm tra.")
BAD_DATA = (422, "INVALID_REQUEST_DATA",
            "Dữ liệu yêu cầu trong CSDL chưa hợp lệ, vui lòng kiểm tra lại.")


def parse_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def validate_request_record(request, items):
    """Trả (checkInDate, checkOutDate) nếu yêu cầu kiểm tra được, ngược lại ném RequestError."""
    if request is None:
        raise RequestError(*NOT_FOUND)
    if request["status"] != config.STATUS_PENDING:
        raise RequestError(*BAD_STATE)
    check_in = parse_date(request["checkInDate"])
    check_out = parse_date(request["checkOutDate"])
    if check_in is None or check_out is None or check_out <= check_in or not items:
        raise RequestError(*BAD_DATA)
    # FR2: loại phòng phải có trong RoomType (LEFT JOIN → totalRooms NULL nếu không có)
    if any(i.get("totalRooms") is None for i in items):
        raise RequestError(*BAD_DATA)
    if any(i["requestedRooms"] is None or i["requestedRooms"] < 1 for i in items):
        raise RequestError(*BAD_DATA)
    return check_in, check_out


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


def format_day(iso):
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def build_summary(items):
    """Câu kết luận chung, ví dụ:
    'KHÔNG ĐỦ PHÒNG — Thiếu 2 phòng Deluxe King (DK) ở đêm 11/12/2026; Deluxe Twin (DT) đủ phòng.'"""
    parts = []
    for it in items:
        name = f"{it['roomTypeName']} ({it['roomTypeId']})"
        if it["isEnough"]:
            parts.append(f"{name} đủ phòng")
        else:
            short_nights = [format_day(n["date"]) for n in it["nights"]
                            if n["available"] < it["requestedRooms"]]
            missing = it["requestedRooms"] - it["minAvailable"]
            parts.append(f"Thiếu {missing} phòng {name} ở đêm {', '.join(short_nights)}")
    verdict = "ĐỦ PHÒNG" if all(it["isEnough"] for it in items) else "KHÔNG ĐỦ PHÒNG"
    text = "; ".join(parts)
    return f"{verdict} — {text[0].upper()}{text[1:]}."


def check_request_availability(request_id):
    """Tiền điều kiện: đã đăng nhập. Hậu điều kiện: mỗi loại phòng có đúng một dòng
    cho mỗi đêm, available ≥ 0, CSDL không đổi. Lỗi CSDL: DbError đi lên cho app.py (503)."""
    request, items, reservations = du_lieu.read_request_snapshot(request_id)
    check_in, check_out = validate_request_record(request, items)

    result_items = []
    for it in items:
        own = [r for r in reservations if r["roomTypeId"] == it["roomTypeId"]]
        nights = count_available_by_night(it["totalRooms"], own, check_in, check_out)
        min_available, is_enough = evaluate(nights, it["requestedRooms"])
        result_items.append({**it, "minAvailable": min_available,
                             "isEnough": is_enough, "nights": nights})

    return {
        "request": {
            "requestId": request["reservationId"],
            "guestName": request["guestName"],
            "source": request["source"],
            "checkInDate": request["checkInDate"],
            "arrivalTime": request["arrivalTime"],
            "checkOutDate": request["checkOutDate"],
            "nights": (check_out - check_in).days,
            "status": request["status"],
        },
        "isAllEnough": all(it["isEnough"] for it in result_items),
        "summaryMessage": build_summary(result_items),
        "items": result_items,
        "checkedAt": datetime.now().isoformat(timespec="seconds"),
        "readOnlyNotice": READ_ONLY_NOTICE,
    }
