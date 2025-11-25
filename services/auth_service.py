from werkzeug.security import generate_password_hash, check_password_hash

from db import create_user, get_user_by_email


class AuthService:
    """Đóng gói nghiệp vụ đăng ký / đăng nhập."""

    def register(self, full_name, email, password, confirm_password):
        full_name = (full_name or "").strip()
        email = (email or "").strip().lower()

        if not full_name or not email or not password:
            return False, "Vui lòng điền đầy đủ thông tin.", None
        if "@" not in email:
            return False, "Email chưa hợp lệ.", None
        if password != confirm_password:
            return False, "Mật khẩu xác nhận không khớp.", None
        if len(password) < 6:
            return False, "Mật khẩu phải có ít nhất 6 ký tự.", None

        existing_user = get_user_by_email(email)
        if existing_user:
            return False, "Email đã được đăng ký. Vui lòng đăng nhập.", None

        password_hash = generate_password_hash(password)
        user_id = create_user(full_name, email, password_hash)
        return True, "Đăng ký thành công! Chào mừng bạn đến với EcoMind.", user_id

    def login(self, email, password):
        email = (email or "").strip().lower()
        if not email or not password:
            return False, "Vui lòng nhập email và mật khẩu.", None

        user = get_user_by_email(email)
        if not user or not check_password_hash(user["password_hash"], password):
            return False, "Email hoặc mật khẩu không đúng.", None

        return True, "Đăng nhập thành công! Chào mừng trở lại.", user

