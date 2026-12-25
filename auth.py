"""Đăng nhập, đăng xuất, chặn yêu cầu chưa đăng nhập (NFR4, PB05)."""
from functools import wraps

from flask import jsonify, session
from werkzeug.security import check_password_hash

import config

MSG_UNAUTHORIZED = "Phiên làm việc đã hết, vui lòng đăng nhập lại."


def login(username, password):
    password_hash = config.USERS.get(username or "")
    if not password_hash or not check_password_hash(password_hash, password or ""):
        return False
    session.clear()
    session.permanent = True  # hết hạn theo config.SESSION_HOURS
    session["username"] = username
    return True


def logout():
    session.clear()


def current_user():
    return session.get("username")


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user():
            return jsonify(error={"code": "UNAUTHORIZED",
                                  "message": MSG_UNAUTHORIZED}), 401
        return view(*args, **kwargs)
    return wrapper
