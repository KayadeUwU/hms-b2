"""Kiểm thử đơn vị cho phần Xử lý (PB01, PB02 – Bảng 2.3), không cần CSDL."""
from datetime import date

import pytest

from xu_ly import count_available_by_night, evaluate, validate_request

# R01–R04 của Bảng 2.3 (chỉ lượt CONFIRMED giao kỳ mới được truy vấn 6.4.2 trả về)
R02 = {"checkInDate": "2026-12-09", "checkOutDate": "2026-12-12", "quantity": 35}
R03 = {"checkInDate": "2026-12-11", "checkOutDate": "2026-12-12", "quantity": 4}
R05 = {"checkInDate": "2026-12-11", "checkOutDate": "2026-12-12", "quantity": 3}
IN, OUT = date(2026, 12, 10), date(2026, 12, 13)


def test_pb01_dieu_kien_hop_le():
    req, errors = validate_request({"roomTypeId": "DK", "checkInDate": "2026-12-10",
                                    "checkOutDate": "2026-12-13", "requestedRooms": 3})
    assert errors == {}
    assert req == {"roomTypeId": "DK", "checkInDate": IN, "checkOutDate": OUT,
                   "requestedRooms": 3}


@pytest.mark.parametrize("data, field, message", [
    ({"checkOutDate": "2026-12-10"}, "checkOutDate", "Ngày trả phòng phải sau ngày nhận phòng."),
    ({"checkOutDate": "2026-12-09"}, "checkOutDate", "Ngày trả phòng phải sau ngày nhận phòng."),
    ({"requestedRooms": 0}, "requestedRooms", "Số phòng cần phải là số nguyên lớn hơn 0."),
    ({"requestedRooms": -2}, "requestedRooms", "Số phòng cần phải là số nguyên lớn hơn 0."),
    ({"requestedRooms": 1.5}, "requestedRooms", "Số phòng cần phải là số nguyên lớn hơn 0."),
    ({"requestedRooms": "3"}, "requestedRooms", "Số phòng cần phải là số nguyên lớn hơn 0."),
    ({"roomTypeId": ""}, "roomTypeId", "Vui lòng chọn loại phòng."),
    ({"checkInDate": "2026-02-30"}, "checkInDate", "Vui lòng nhập ngày nhận phòng hợp lệ."),
    ({"checkInDate": "10/12/2026"}, "checkInDate", "Vui lòng nhập ngày nhận phòng hợp lệ."),
], ids=["tra_bang_nhan", "tra_truoc_nhan", "so_phong_0", "so_phong_am", "so_phong_le",
        "so_phong_chuoi", "thieu_loai_phong", "ngay_khong_co_that", "sai_dinh_dang_ngay"])
def test_pb01_dau_vao_khong_hop_le(data, field, message):
    base = {"roomTypeId": "DK", "checkInDate": "2026-12-10",
            "checkOutDate": "2026-12-13", "requestedRooms": 3}
    req, errors = validate_request({**base, **data})
    assert req is None
    assert errors == {field: message}


def test_pb01_thieu_tat_ca_truong():
    req, errors = validate_request({})
    assert req is None
    assert set(errors) == {"roomTypeId", "checkInDate", "checkOutDate", "requestedRooms"}


def test_pb02_tinh_tung_dem():
    nights = count_available_by_night(40, [R02, R03], IN, OUT)
    assert [n["date"] for n in nights] == ["2026-12-10", "2026-12-11", "2026-12-12"]
    assert [n["booked"] for n in nights] == [35, 39, 0]
    assert [n["available"] for n in nights] == [5, 1, 40]
    assert not any(n["overbooked"] for n in nights)


def test_pb02_du_phong_khi_yeu_cau_1():
    nights = count_available_by_night(40, [R02, R03], IN, OUT)
    assert evaluate(nights, 1) == (1, True)


def test_pb02_thieu_phong_khi_yeu_cau_3():
    nights = count_available_by_night(40, [R02, R03], IN, OUT)
    assert evaluate(nights, 3) == (1, False)


def test_pb02_nhan_vuot():
    nights = count_available_by_night(40, [R02, R03, R05], IN, OUT)
    dem_11 = nights[1]
    assert dem_11 == {"date": "2026-12-11", "booked": 42, "available": 0, "overbooked": True}
    assert evaluate(nights, 1) == (0, False)


def test_ngay_tra_khong_tinh_la_mot_dem():
    one_night = count_available_by_night(40, [R02], date(2026, 12, 11), date(2026, 12, 12))
    assert len(one_night) == 1
