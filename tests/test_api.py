"""Kiểm thử tích hợp qua API (PB01–PB06 – Bảng 2.3)."""
import sqlite3
import threading
import time

import pytest

import config
import du_lieu

SEARCH = {"roomTypeId": "DK", "checkInDate": "2026-12-10",
          "checkOutDate": "2026-12-13", "requestedRooms": 3}


# ---- PB05: quyền truy cập ----
@pytest.mark.parametrize("method, url", [("get", "/api/room-types"), ("post", "/api/search")],
                         ids=["room-types", "search"])
def test_pb05_chua_dang_nhap_bi_tu_choi(client, method, url):
    res = getattr(client, method)(url, json=SEARCH)
    assert res.status_code == 401
    assert res.get_json()["error"] == {
        "code": "UNAUTHORIZED", "message": "Phiên làm việc đã hết, vui lòng đăng nhập lại."}


def test_pb05_sai_mat_khau(client):
    res = client.post("/api/login", json={"username": "nhanvien", "password": "sai"})
    assert res.status_code == 401
    assert res.get_json()["error"]["code"] == "INVALID_LOGIN"


def test_pb05_dang_xuat_xong_bi_chan(logged_in):
    assert logged_in.post("/api/logout").status_code == 204
    assert logged_in.post("/api/search", json=SEARCH).status_code == 401


def test_trang_tra_cuu_chuyen_ve_dang_nhap(client):
    res = client.get("/")
    assert res.status_code == 302 and res.headers["Location"].endswith("/login")


@pytest.mark.parametrize("sql", [
    "INSERT INTO Reservation VALUES ('X1', '2026-12-10', '2026-12-11', 'CONFIRMED')",
    "UPDATE RoomType SET totalRooms = 99 WHERE roomTypeId = 'DK'",
    "DELETE FROM ReservationDetail",
], ids=["insert", "update", "delete"])
def test_pb05_ket_noi_chi_doc_tu_choi_lenh_ghi(db_path, sql):
    conn = du_lieu.open_read_only()
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        conn.execute(sql)
    conn.close()
    check = sqlite3.connect(db_path)
    assert check.execute("SELECT totalRooms FROM RoomType WHERE roomTypeId='DK'").fetchone()[0] == 40
    assert check.execute("SELECT COUNT(*) FROM ReservationDetail").fetchone()[0] == 4
    assert check.execute("SELECT COUNT(*) FROM Reservation").fetchone()[0] == 4
    check.close()


# ---- Danh mục loại phòng ----
def test_room_types(logged_in):
    res = logged_in.get("/api/room-types")
    assert res.status_code == 200
    data = res.get_json()
    assert len(data) == 6
    assert {"roomTypeId": "DK", "roomTypeName": "Deluxe King", "totalRooms": 40} in data
    assert sum(r["totalRooms"] for r in data) == 140


# ---- PB01 ----
def test_pb01_ngay_tra_khong_sau_ngay_nhan(logged_in):
    res = logged_in.post("/api/search", json={**SEARCH, "checkOutDate": "2026-12-10"})
    assert res.status_code == 400
    assert res.get_json() == {"error": {
        "code": "INVALID_INPUT", "message": "Dữ liệu tra cứu chưa hợp lệ.",
        "fields": {"checkOutDate": "Ngày trả phòng phải sau ngày nhận phòng."}}}


def test_pb01_loai_phong_khong_ton_tai(logged_in):
    res = logged_in.post("/api/search", json={**SEARCH, "roomTypeId": "XX"})
    assert res.status_code == 400
    assert res.get_json()["error"]["fields"] == {
        "roomTypeId": "Loại phòng không tồn tại, vui lòng chọn lại."}


def test_pb01_than_khong_phai_json(logged_in):
    res = logged_in.post("/api/search", data="abc", content_type="text/plain")
    assert res.status_code == 400


# ---- PB02, PB03 ----
def test_pb02_du_phong_yeu_cau_1(logged_in):
    res = logged_in.post("/api/search", json={**SEARCH, "requestedRooms": 1})
    data = res.get_json()
    assert res.status_code == 200
    assert [n["available"] for n in data["nights"]] == [5, 1, 40]
    assert data["minAvailable"] == 1 and data["isEnough"] is True


def test_pb02_pb03_khong_du_yeu_cau_3_dung_vi_du_json(logged_in):
    res = logged_in.post("/api/search", json=SEARCH)
    assert res.status_code == 200
    assert res.get_json() == {
        "roomTypeId": "DK", "roomTypeName": "Deluxe King", "totalRooms": 40,
        "checkInDate": "2026-12-10", "checkOutDate": "2026-12-13",
        "requestedRooms": 3,
        "nights": [
            {"date": "2026-12-10", "booked": 35, "available": 5, "overbooked": False},
            {"date": "2026-12-11", "booked": 39, "available": 1, "overbooked": False},
            {"date": "2026-12-12", "booked": 0, "available": 40, "overbooked": False}],
        "minAvailable": 1, "isEnough": False}


def test_pb02_nhan_vuot(db_path_r05):
    from app import app
    client = app.test_client()
    client.post("/api/login", json={"username": "nhanvien", "password": "nhanvien@123"})
    data = client.post("/api/search", json={**SEARCH, "requestedRooms": 1}).get_json()
    assert data["nights"][1] == {"date": "2026-12-11", "booked": 42,
                                 "available": 0, "overbooked": True}
    assert all(n["available"] >= 0 for n in data["nights"])
    assert data["minAvailable"] == 0 and data["isEnough"] is False


# ---- PB04 ----
def test_pb04_loi_csdl_tra_503(logged_in, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "khong_ton_tai.db"))
    for res in (logged_in.post("/api/search", json={**SEARCH, "requestedRooms": 2}),
                logged_in.get("/api/room-types")):
        assert res.status_code == 503
        body = res.get_json()
        assert body == {"error": {
            "code": "DB_ERROR",
            "message": "Không tra cứu được do lỗi kết nối dữ liệu. Vui lòng thử lại sau."}}
        assert "nights" not in body and "isEnough" not in body


# ---- PB06 ----
def test_pb06_doc_dong_thoi_khi_co_cap_nhat_va_duoi_2_giay(db_path):
    from app import app
    stop = threading.Event()

    def writer():
        conn = sqlite3.connect(db_path, timeout=5)
        i = 0
        while not stop.is_set():
            # cập nhật hai bảng trong 1 giao dịch; giữa hai bước tổng không nhất quán
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("UPDATE RoomType SET totalRooms = 41 WHERE roomTypeId = 'DK'")
            conn.execute("UPDATE ReservationDetail SET quantity = 36 WHERE reservationId = 'R02'")
            conn.execute("ROLLBACK" if i % 2 else "COMMIT")
            conn.execute("UPDATE RoomType SET totalRooms = 40 WHERE roomTypeId = 'DK'")
            conn.execute("UPDATE ReservationDetail SET quantity = 35 WHERE reservationId = 'R02'")
            conn.commit()
            i += 1
            time.sleep(0.005)  # nhịp cập nhật dày nhưng vẫn giống thực tế
        conn.close()

    results, errors, durations = [], [], []

    def reader():
        client = app.test_client()
        client.post("/api/login", json={"username": "nhanvien", "password": "nhanvien@123"})
        for _ in range(10):
            t0 = time.perf_counter()
            res = client.post("/api/search", json=SEARCH)
            durations.append(time.perf_counter() - t0)
            if res.status_code == 200:
                results.append(res.get_json())
            else:
                errors.append(res.status_code)

    w = threading.Thread(target=writer)
    w.start()
    readers = [threading.Thread(target=reader) for _ in range(5)]
    for t in readers:
        t.start()
    for t in readers:
        t.join()
    stop.set()
    w.join()

    assert errors == [] and len(results) == 50
    assert max(durations) <= 2.0  # NFR1
    for r in results:
        # mỗi kết quả phải khớp một trạng thái nguyên vẹn: (40, 35) hoặc (41, 36)
        state = (r["totalRooms"], r["nights"][0]["booked"])
        assert state in {(40, 35), (41, 36)}
        assert r["nights"][0]["available"] == 5
