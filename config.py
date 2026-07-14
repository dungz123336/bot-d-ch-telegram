"""Đọc cấu hình từ file .env"""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _require(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise SystemExit(
            f"[LỖI] Thiếu biến môi trường {name}. "
            f"Hãy copy .env.example thành .env và điền thông tin."
        )
    return value


API_ID = int(_require("API_ID"))
API_HASH = _require("API_HASH")
# ID tài khoản của BẠN (acc đang chạy bot + chat với người khác)
OWNER_ID = int(os.getenv("OWNER_ID") or os.getenv("ADMIN_ID") or "0")
if not OWNER_ID:
    raise SystemExit("[LỖI] Thiếu OWNER_ID hoặc ADMIN_ID trong .env")

# Ngôn ngữ bạn muốn ĐỌC (thường là vi)
READ_LANG = (
    os.getenv("READ_LANG") or os.getenv("ADMIN_LANG") or "vi"
).strip() or "vi"

# Ngôn ngữ mặc định khi GỬI cho người nước ngoài
DEFAULT_LANG = os.getenv("DEFAULT_LANG", "en").strip() or "en"

SESSION_NAME = os.getenv("SESSION_NAME", "my_account_session").strip() or "my_account_session"
SESSION_PATH = str(BASE_DIR / SESSION_NAME)

# Cách hiện bản dịch tin NHẬN:
#   saved = chỉ gửi vào "Tin nhắn đã lưu" (người kia không thấy)
#   chat  = reply ngay trong chat (người kia CÓ THỂ thấy dòng dịch)
#   both  = cả hai
INCOMING_MODE = (os.getenv("INCOMING_MODE", "saved") or "saved").strip().lower()

# Xóa tin lệnh của bạn sau khi đã dịch và gửi (en: ...)
DELETE_COMMAND = (os.getenv("DELETE_COMMAND", "1") or "1").strip() in (
    "1",
    "true",
    "yes",
    "on",
)

# Tương thích tên cũ
ADMIN_ID = OWNER_ID
ADMIN_LANG = READ_LANG
