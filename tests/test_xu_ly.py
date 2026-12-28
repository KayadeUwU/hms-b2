"""Kiểm thử đơn vị phần Xử lý (PB01–PB03, Bảng 4.6), không cần CSDL."""
from datetime import date

import pytest

from xu_ly import (RequestError, build_summary, count_available_by_night, evaluate,
                   validate_request_record)

R02 = {"checkInDate": "2026-12-09", "checkOutDate": "2026-12-12", "quantity": 35}
R03 = {"checkInDate": "2026-12-11", "checkOutDate": "2026-12-12", "quantity": 4}
R05 = {"checkInDate": "2026-12-11", "checkOutDate": "2026-12-12", "quantity": 3}
IN, OUT = date(2026, 12, 10), date(2026, 12, 13)

PENDING = {"reservationId": "REQ-002", "status": "PENDING",
           "checkInDate": "2026-12-10", "checkOutDate": "2026-12-13"}
ITEMS = [{"roomTypeId": "DK", "totalRooms": 40, "requestedRooms": 1}]


def test_pb01_yeu_cau_hop_le():
    assert validate_request_record(PENDING, ITEMS) == (IN, OUT)


@pytest.mark.parametrize("request_, items, status", [
    (None, [], 404),
    ({**PENDING, "status": "CONFIRMED"}, ITEMS, 409),
    ({**PENDING, "status": "CANCELLED"}, ITEMS, 409),
    (PENDING, [], 422),
    ({**PENDING, "checkOutDate": "2026-12-10"}, ITEMS, 422),
    ({**PENDING, "checkInDate": "10/12/2026"}, ITEMS, 422),
    (PENDING, [{"roomTypeId": "DK", "totalRooms": 40, "requestedRooms": 0}], 422),
    (PENDING, [{"roomTypeId": "XX", "totalRooms": None, "requestedRooms": 1}], 422),
], ids=["khong_ton_tai", "da_xac_nhan", "da_huy", "khong_co_chi_tiet",
        "ngay_tra_khong_sau_ngay_nhan", "sai_dinh_dang_ngay", "so_phong_0",
        "loai_phong_khong_hop_le"])
def test_pb04_yeu_cau_khong_kiem_tra_duoc(request_, items, status):
    with pytest.raises(RequestError) as e:
        validate_request_record(request_, items)
    assert e.value.status == status


def test_pb02_tinh_tung_dem():
    nights = count_available_by_night(40, [R02, R03], IN, OUT)
    assert [n["date"] for n in nights] == ["2026-12-10", "2026-12-11", "2026-12-12"]
    assert [n["booked"] for n in nights] == [35, 39, 0]
    assert [n["available"] for n in nights] == [5, 1, 40]
    assert not any(n["overbooked"] for n in nights)


def test_pb02_du_va_thieu():
    nights = count_available_by_night(40, [R02, R03], IN, OUT)
    assert evaluate(nights, 1) == (1, True)
    assert evaluate(nights, 3) == (1, False)


def test_pb02_nhan_vuot():
    nights = count_available_by_night(40, [R02, R03, R05], IN, OUT)
    assert nights[1] == {"date": "2026-12-11", "booked": 42, "available": 0, "overbooked": True}


def test_ngay_tra_khong_tinh_la_mot_dem():
    assert len(count_available_by_night(40, [R02], date(2026, 12, 11), date(2026, 12, 12))) == 1


def test_pb03_cau_ket_luan():
    dk = {"roomTypeId": "DK", "roomTypeName": "Deluxe King", "requestedRooms": 3,
          "minAvailable": 1, "isEnough": False,
          "nights": count_available_by_night(40, [R02, R03], IN, OUT)}
    dt = {"roomTypeId": "DT", "roomTypeName": "Deluxe Twin", "requestedRooms": 2,
          "minAvailable": 12, "isEnough": True, "nights": []}
    assert build_summary([dk, dt]) == ("KHÔNG ĐỦ PHÒNG — Thiếu 2 phòng Deluxe King (DK) "
                                       "ở đêm 11/12/2026; Deluxe Twin (DT) đủ phòng.")
    assert build_summary([dt]) == "ĐỦ PHÒNG — Deluxe Twin (DT) đủ phòng."
