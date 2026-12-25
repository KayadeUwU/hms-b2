"""Flask: các đường dẫn API (Bảng 7.4), đổi kết quả và lỗi sang JSON và mã HTTP."""
from flask import Flask, jsonify, redirect, request, send_from_directory

import auth
import config
import du_lieu
import xu_ly

MSG_DB_ERROR = "Không tra cứu được do lỗi kết nối dữ liệu. Vui lòng thử lại sau."
MSG_INVALID_LOGIN = "Tên đăng nhập hoặc mật khẩu không đúng."

app = Flask(__name__, static_folder="static", static_url_path="/static")
app.config.update(SECRET_KEY=config.SECRET_KEY,
                  SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SAMESITE="Lax")


def error(code, message, status):
    return jsonify(error={"code": code, "message": message}), status


@app.errorhandler(du_lieu.DbError)
def handle_db_error(e):
    app.logger.error("Lỗi CSDL: %s (%s)", e, e.__cause__)
    return error("DB_ERROR", MSG_DB_ERROR, 503)


# ---- Hai trang giao diện ----
@app.get("/")
def index_page():
    if not auth.current_user():
        return redirect("/login")
    return send_from_directory(app.static_folder, "index.html")


@app.get("/login")
def login_page():
    return send_from_directory(app.static_folder, "login.html")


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
