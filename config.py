"""Cấu hình chung: đường dẫn CSDL, khóa phiên, tài khoản nhân viên (Bảng 6.6)."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DB_PATH = os.environ.get("HMS_DB_PATH", os.path.join(BASE_DIR, "hotel.db"))

# Khóa phiên không viết trong mã (Bảng 7.2)
SECRET_KEY = os.environ["HMS_SECRET_KEY"]

SESSION_HOURS = 8  # phiên đăng nhập hết hạn sau một ca làm việc

STATUS_PENDING = "PENDING"  # yêu cầu từ B1 đang chờ kiểm tra

# CSDL khách sạn chưa có thực thể nhân viên (Mục 6.4) nên tạm dùng danh sách này.
# Mật khẩu chỉ lưu dạng băm (werkzeug.security.generate_password_hash).
USERS = {
    # mật khẩu mẫu: nhanvien@123
    "nhanvien": "scrypt:32768:8:1$NxApj4r7UX7q5Glm$0513b11ca03af9b00b8ea36cb220b428967fa9d6853b9c9e353338f6e79de2ca558cd96840ef2924b419a2ad60f1ac34ba9cf32396c34bc1501ed6e4d77c5e29",
    # mật khẩu mẫu: letan@123
    "letan": "scrypt:32768:8:1$4KeNfzt5JtpkVmAQ$92ee4a16036b10c351291eb4d7f47290fde9a51917d42256d702bec0f9cb6a9cbb82acddd8b73f592d275ba50c0e073b3037ecbed17cfa8e965fae1879c4d9c6",
}
