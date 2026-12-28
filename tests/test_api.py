"""Kiểm thử tích hợp qua API trên CSDL mẫu (PB01–PB06, Bảng 4.6)."""
import sqlite3
import threading
import time

import pytest

import config
import du_lieu

URL = "/api/requests/{}/availability"


def nights_of(item):
    return [n["available"] for n in item["nights"]]


# ---- PB05: quyền truy cập ----
@pytest.mark.parametrize("url", ["/api/requests", URL.format("REQ-001")],
                         ids=["danh_sach", "kiem_tra"])
def test_pb05_chua_dang_nhap_bi_tu_choi(client, url):
    res = client.get(url)
    assert res.status_code == 401
    assert res.get_json()["error"] == {
        "code": "UNAUTHORIZED", "message": "Phiên làm việc đã hết, vui lòng đăng nhập lại."}


def test_pb05_sai_mat_khau(client):
    res = client.post("/api/login", json={"username": "nhanvien", "password": "sai"})
    assert res.status_code == 401
    assert res.get_json()["error"]["code"] == "INVALID_LOGIN"


def test_pb05_dang_xuat_xong_bi_chan(logged_in):
    assert logged_in.post("/api/logout").status_code == 204
    assert logged_in.get("/api/requests").status_code == 401


def test_trang_chinh_chuyen_ve_dang_nhap(client):
    res = client.get("/")
    assert res.status_code == 302 and res.headers["Location"].endswith("/login")


def test_pb05_phien_co_thoi_han_va_cookie_httponly(client):
    res = client.post("/api/login", json={"username": "nhanvien", "password": "nhanvien@123"})
    cookie = res.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie
    assert "Expires=" in cookie  # phiên hết hạn sau config.SESSION_HOURS giờ


def test_pb05_da_dang_nhap_vao_trang_chinh_co_ten_nhan_vien(logged_in):
    assert logged_in.get("/login").status_code == 302  # đã đăng nhập thì không hiện lại form
    page = logged_in.get("/").get_data(as_text=True)
    assert '<strong id="user-name">nhanvien</strong>' in page


# ---- Phần cơ bản của website: lỗi chung, tiêu đề bảo mật ----
def test_duong_dan_khong_ton_tai(logged_in):
    api = logged_in.get("/api/khong-co")
    assert api.status_code == 404
    assert api.get_json()["error"]["code"] == "NOT_FOUND"
    page = logged_in.get("/trang-khong-co")
    assert page.status_code == 404 and "Không tìm thấy trang" in page.get_data(as_text=True)


def test_fr6_loi_xu_ly_tra_500_khong_co_ket_luan(logged_in, monkeypatch):
    import xu_ly

    def hong(_):
        raise RuntimeError("lỗi giả lập")
    monkeypatch.setattr(xu_ly, "check_request_availability", hong)
    res = logged_in.get(URL.format("REQ-001"))
    assert res.status_code == 500
    assert res.get_json() == {"error": {
        "code": "INTERNAL_ERROR",
        "message": "Đã xảy ra lỗi trong quá trình xử lý, vui lòng thử lại sau."}}


def test_tieu_de_bao_mat_va_khong_luu_dem(logged_in):
    res = logged_in.get("/api/requests")
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"
    assert res.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("sql", [
    "INSERT INTO Reservation VALUES ('X1','A','Web','2026-12-10','14:00','2026-12-11','PENDING')",
    "UPDATE Reservation SET status = 'CONFIRMED' WHERE reservationId = 'REQ-001'",
    "DELETE FROM ReservationDetail",
    "UPDATE RoomType SET totalRooms = 99",
], ids=["insert", "update_trang_thai", "delete", "update_tong_phong"])
def test_pb05_ket_noi_chi_doc_tu_choi_lenh_ghi(db_path, sql):
    conn = du_lieu.open_read_only()
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        conn.execute(sql)
    conn.close()
    check = sqlite3.connect(db_path)
    assert check.execute("SELECT status FROM Reservation WHERE reservationId='REQ-001'"
                         ).fetchone()[0] == "PENDING"
    assert check.execute("SELECT COUNT(*) FROM ReservationDetail").fetchone()[0] == 14
    assert check.execute("SELECT SUM(totalRooms) FROM RoomType").fetchone()[0] == 140
    check.close()


# ---- PB01: danh sách và tìm kiếm yêu cầu chờ kiểm tra ----
def test_pb01_danh_sach_chi_gom_yeu_cau_pending(logged_in):
    data = logged_in.get("/api/requests").get_json()
    assert [r["requestId"] for r in data] == ["REQ-001", "REQ-002", "REQ-003"]
    assert data[0] == {
        "requestId": "REQ-001", "guestName": "Đoàn Công ty Minh Anh",
        "source": "Email / Đại lý", "checkInDate": "2026-12-10", "arrivalTime": "14:00",
        "checkOutDate": "2026-12-13", "nights": 3,
        "items": [{"roomTypeId": "DK", "requestedRooms": 3},
                  {"roomTypeId": "DT", "requestedRooms": 2}]}


@pytest.mark.parametrize("q, expected", [
    ("REQ-001", ["REQ-001"]),
    ("req-002", ["REQ-002"]),
    ("Minh Anh", ["REQ-001"]),
    ("đoàn", ["REQ-001", "REQ-003"]),
    ("doan", ["REQ-001", "REQ-003"]),
    ("PHƯƠNG NAM", ["REQ-003"]),
    ("REQ-004", []),
    ("khong co", []),
], ids=["ma", "ma_chu_thuong", "ten", "co_dau", "khong_dau", "chu_hoa_co_dau",
        "yeu_cau_da_huy", "khong_khop"])
def test_pb01_tim_kiem(logged_in, q, expected):
    data = logged_in.get("/api/requests", query_string={"q": q}).get_json()
    assert [r["requestId"] for r in data] == expected


# ---- PB02, PB03: kiểm tra khả năng đáp ứng ----
def test_pb02_pb03_req001_nhieu_loai_phong_khong_du(logged_in):
    data = logged_in.get(URL.format("REQ-001")).get_json()
    assert data["request"] == {
        "requestId": "REQ-001", "guestName": "Đoàn Công ty Minh Anh",
        "source": "Email / Đại lý", "checkInDate": "2026-12-10", "arrivalTime": "14:00",
        "checkOutDate": "2026-12-13", "nights": 3, "status": "PENDING"}
    dk, dt = data["items"]
    assert (dk["roomTypeId"], nights_of(dk), dk["minAvailable"], dk["isEnough"]) == \
        ("DK", [5, 1, 40], 1, False)
    assert [n["booked"] for n in dk["nights"]] == [35, 39, 0]
    assert (dt["roomTypeId"], nights_of(dt), dt["minAvailable"], dt["isEnough"]) == \
        ("DT", [12, 15, 30], 12, True)
    assert data["isAllEnough"] is False
    assert data["summaryMessage"] == ("KHÔNG ĐỦ PHÒNG — Thiếu 2 phòng Deluxe King (DK) "
                                      "ở đêm 11/12/2026; Deluxe Twin (DT) đủ phòng.")
    assert "không giữ phòng" in data["readOnlyNotice"]


def test_pb02_req002_du_phong_bo_qua_r01_r04(logged_in):
    data = logged_in.get(URL.format("REQ-002")).get_json()
    (dk,) = data["items"]
    assert nights_of(dk) == [5, 1, 40] and dk["minAvailable"] == 1
    assert data["isAllEnough"] is True
    assert data["summaryMessage"].startswith("ĐỦ PHÒNG")


def test_pb02_req003_thieu_dk_du_es(logged_in):
    data = logged_in.get(URL.format("REQ-003")).get_json()
    dk, es = data["items"]
    assert nights_of(dk) == [1, 40] and dk["isEnough"] is False
    assert nights_of(es) == [12, 12] and es["isEnough"] is True
    assert data["isAllEnough"] is False


def test_pb02_yeu_cau_pending_khac_khong_bi_tru(logged_in):
    # REQ-001 cũng xin DK cùng kỳ nhưng còn PENDING nên không làm giảm phòng của REQ-002
    data = logged_in.get(URL.format("REQ-002")).get_json()
    assert [n["booked"] for n in data["items"][0]["nights"]] == [35, 39, 0]


def test_pb02_req003_nhan_vuot_voi_r05(client_r05):
    data = client_r05.get(URL.format("REQ-003")).get_json()
    dk = data["items"][0]
    assert dk["nights"][0] == {"date": "2026-12-11", "booked": 42,
                               "available": 0, "overbooked": True}
    assert all(n["available"] >= 0 for n in dk["nights"])
    assert dk["minAvailable"] == 0 and data["isAllEnough"] is False


# ---- PB04: lỗi ----
@pytest.mark.parametrize("request_id, status, code, message", [
    ("REQ-999", 404, "REQUEST_NOT_FOUND", "Không tìm thấy yêu cầu đặt phòng."),
    ("REQ-004", 409, "INVALID_REQUEST_STATE", "Yêu cầu này không còn ở trạng thái chờ kiểm tra."),
    ("R02", 409, "INVALID_REQUEST_STATE", "Yêu cầu này không còn ở trạng thái chờ kiểm tra."),
], ids=["khong_ton_tai", "yeu_cau_da_huy", "luot_dat_da_xac_nhan"])
def test_pb04_ma_loi(logged_in, request_id, status, code, message):
    res = logged_in.get(URL.format(request_id))
    assert res.status_code == status
    assert res.get_json() == {"error": {"code": code, "message": message}}


def test_pb04_du_lieu_nguon_khong_hop_le_422(logged_in, db_path):
    conn = sqlite3.connect(db_path)
    conn.execute("INSERT INTO Reservation VALUES "
                 "('REQ-005','Khách thiếu chi tiết','Email','2026-12-10','10:00','2026-12-11','PENDING')")
    conn.commit()
    conn.close()
    res = logged_in.get(URL.format("REQ-005"))
    assert res.status_code == 422
    assert res.get_json()["error"]["code"] == "INVALID_REQUEST_DATA"


def test_pb04_loai_phong_khong_hop_le_422(logged_in, db_path):
    # FR2: loại phòng phải có trong RoomType (CSDL nguồn có thể không bật khóa ngoại)
    conn = sqlite3.connect(db_path)  # sqlite3 mặc định không kiểm khóa ngoại
    conn.execute("INSERT INTO Reservation VALUES "
                 "('REQ-006','Khách loại phòng lạ','Website','2026-12-10','10:00','2026-12-11','PENDING')")
    conn.execute("INSERT INTO ReservationDetail VALUES ('REQ-006','XX',1)")
    conn.commit()
    conn.close()
    res = logged_in.get(URL.format("REQ-006"))
    assert res.status_code == 422
    assert res.get_json()["error"]["code"] == "INVALID_REQUEST_DATA"
    assert "isAllEnough" not in res.get_json()


def test_pb04_loi_csdl_tra_503(logged_in, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "khong_ton_tai.db"))
    for res in (logged_in.get(URL.format("REQ-001")), logged_in.get("/api/requests")):
        assert res.status_code == 503
        assert res.get_json() == {"error": {
            "code": "DB_ERROR",
            "message": "Không tra cứu được do lỗi kết nối dữ liệu. Vui lòng thử lại sau."}}


# ---- PB06: snapshot, đồng thời, hiệu năng ----
def test_pb06_doc_dong_thoi_khi_co_cap_nhat_va_duoi_2_giay(db_path):
    from app import app
    stop = threading.Event()

    def writer():
        conn = sqlite3.connect(db_path, timeout=5)
        i = 0
        while not stop.is_set():
            # đổi tổng phòng và một lượt đặt trong cùng 1 giao dịch
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("UPDATE RoomType SET totalRooms = 41 WHERE roomTypeId = 'DK'")
            conn.execute("UPDATE ReservationDetail SET quantity = 36 WHERE reservationId = 'R02'")
            conn.execute("ROLLBACK" if i % 2 else "COMMIT")
            conn.execute("UPDATE RoomType SET totalRooms = 40 WHERE roomTypeId = 'DK'")
            conn.execute("UPDATE ReservationDetail SET quantity = 35 WHERE reservationId = 'R02'")
            conn.commit()
            i += 1
            time.sleep(0.005)
        conn.close()

    results, errors, durations = [], [], []

    def reader():
        client = app.test_client()
        client.post("/api/login", json={"username": "nhanvien", "password": "nhanvien@123"})
        for _ in range(10):
            t0 = time.perf_counter()
            res = client.get(URL.format("REQ-001"))
            durations.append(time.perf_counter() - t0)
            (results if res.status_code == 200 else errors).append(
                res.get_json() if res.status_code == 200 else res.status_code)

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
        dk = r["items"][0]
        # mỗi kết quả phải ứng với một trạng thái nguyên vẹn: (40, 35) hoặc (41, 36)
        assert (dk["totalRooms"], dk["nights"][0]["booked"]) in {(40, 35), (41, 36)}
        assert dk["nights"][0]["available"] == 5
