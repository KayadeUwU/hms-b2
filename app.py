"""Flask: các đường dẫn API (Bảng 8.4), đổi kết quả và lỗi sang JSON và mã HTTP."""
import os
from datetime import timedelta
from html import escape

from flask import Flask, jsonify, redirect, request, send_from_directory
from werkzeug.exceptions import HTTPException

import auth
import config
import du_lieu
import xu_ly

MSG_DB_ERROR = "Không tra cứu được do lỗi kết nối dữ liệu. Vui lòng thử lại sau."
MSG_INVALID_LOGIN = "Tên đăng nhập hoặc mật khẩu không đúng."
MSG_NOT_FOUND = "Không tìm thấy đường dẫn yêu cầu."
MSG_INTERNAL = "Đã xảy ra lỗi trong quá trình xử lý, vui lòng thử lại sau."

app = Flask(__name__, static_folder="static", static_url_path="/static")
app.config.update(SECRET_KEY=config.SECRET_KEY,
                  SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SAMESITE="Lax",
                  # Khi triển khai qua HTTPS (Mục 6.1) đặt HMS_COOKIE_SECURE=1
                  SESSION_COOKIE_SECURE=os.environ.get("HMS_COOKIE_SECURE") == "1",
                  PERMANENT_SESSION_LIFETIME=timedelta(hours=config.SESSION_HOURS))


def error(code, message, status):
    return jsonify(error={"code": code, "message": message}), status


def is_api():
    return request.path.startswith("/api/")


@app.after_request
def security_headers(res):
    res.headers["X-Content-Type-Options"] = "nosniff"
    res.headers["X-Frame-Options"] = "DENY"
    res.headers["Referrer-Policy"] = "same-origin"
    if is_api():
        res.headers["Cache-Control"] = "no-store"  # kết quả luôn đọc mới từ CSDL
    return res


@app.errorhandler(du_lieu.DbError)
def handle_db_error(e):
    app.logger.error("Lỗi CSDL: %s (%s)", e, e.__cause__)
    return error("DB_ERROR", MSG_DB_ERROR, 503)


@app.errorhandler(404)
def handle_not_found(e):
    if is_api():
        return error("NOT_FOUND", MSG_NOT_FOUND, 404)
    return send_from_directory(app.static_folder, "404.html"), 404


@app.errorhandler(Exception)
def handle_unexpected(e):
    """FR6: lỗi khi xử lý chỉ trả thông báo lỗi, không trả kết luận."""
    if isinstance(e, HTTPException):
        return e
    app.logger.exception("Lỗi xử lý: %s", e)
    if is_api():
        return error("INTERNAL_ERROR", MSG_INTERNAL, 500)
    return MSG_INTERNAL, 500, {"Content-Type": "text/plain; charset=utf-8"}


# ---- Hai trang giao diện ----
@app.get("/")
def index_page():
    user = auth.current_user()
    if not user:
        return redirect("/login")
    with open(os.path.join(app.static_folder, "index.html"), encoding="utf-8") as f:
        page = f.read()
    # tên nhân viên lấy từ phiên phía máy chủ, mở tab mới vẫn hiện đúng
    page = page.replace('<strong id="user-name"></strong>',
                        f'<strong id="user-name">{escape(user)}</strong>')
    return page, 200, {"Content-Type": "text/html; charset=utf-8"}


@app.get("/login")
def login_page():
    if auth.current_user():
        return redirect("/")
    return send_from_directory(app.static_folder, "login.html")


@app.get("/favicon.ico")
def favicon():
    return send_from_directory(app.static_folder, "favicon.svg", mimetype="image/svg+xml")


# ---- API ----
@app.post("/api/login")
def api_login():
    data = request.get_json(silent=True) or {}
    if not auth.login(data.get("username"), data.get("password")):
        return error("INVALID_LOGIN", MSG_INVALID_LOGIN, 401)
    return jsonify(username=auth.current_user()), 200


@app.post("/api/logout")
def api_logout():
    auth.logout()
    return "", 204


@app.get("/api/requests")
@auth.login_required
def api_requests():
    return jsonify(du_lieu.list_pending_requests(request.args.get("q", ""))), 200


@app.get("/api/requests/<request_id>/availability")
@auth.login_required
def api_availability(request_id):
    try:
        result = xu_ly.check_request_availability(request_id)
    except xu_ly.RequestError as e:
        return error(e.code, e.message, e.status)
    return jsonify(result), 200


if __name__ == "__main__":
    app.run(debug=False)
