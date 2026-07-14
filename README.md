# Telegram Admin Translate Bot

Bot kết nối **tài khoản Telegram của bạn** (userbot Telethon).  
Tài khoản **Admin** nhắn tin riêng cho bạn để:

1. **Dịch** nội dung sang ngôn ngữ bất kỳ  
2. **Gửi** tin đã dịch tới người nhận (từ tài khoản của bạn)  
3. **Nhận thông báo** tin nhắn đến (đã dịch) và **trả lời nhanh**

---

## Cài đặt (Windows)

### 1. Lấy API Telegram

1. Vào https://my.telegram.org/apps  
2. Tạo app → lấy `API_ID` và `API_HASH`

### 2. Lấy Admin ID

Nhắn cho [@userinfobot](https://t.me/userinfobot) hoặc [@getidsbot](https://t.me/getidsbot) bằng **tài khoản Admin** → copy số ID.

### 3. Cấu hình

```powershell
cd "$env:USERPROFILE\Desktop\telegram-admin-translate"
copy .env.example .env
notepad .env
```

Điền:

```env
API_ID=37409809
API_HASH=your_hash
ADMIN_ID=123456789
DEFAULT_LANG=en
ADMIN_LANG=vi
SESSION_NAME=my_account_session
```

### 4. Cài thư viện & chạy

```powershell
py -3 -m pip install -r requirements.txt
py -3 bot.py
```

Lần đầu sẽ hỏi **số điện thoại** + **mã OTP** Telegram (tài khoản chính của bạn).  
Sau đó file `my_account_session.session` được tạo — lần sau không cần đăng nhập lại.

> Nếu bạn đã có session ở `Desktop\Tool Tele\my_account_session.session`,  
> copy file đó vào thư mục này (đúng `SESSION_NAME` trong `.env`).

---

## Cách dùng (từ tài khoản Admin)

Nhắn **chat riêng** với tài khoản đang chạy bot:

| Lệnh | Ý nghĩa |
|------|---------|
| `/send @user en Xin chào` | Dịch sang English rồi gửi cho @user |
| `/send @user ja Cảm ơn` | Dịch sang tiếng Nhật rồi gửi |
| `/send @user Nội dung` | Gửi bằng ngôn ngữ mặc định |
| `/dich en Xin chào` | Chỉ dịch, không gửi |
| `/lang en` | Đặt ngôn ngữ mặc định |
| `/auto on` / `/auto off` | Bật/tắt thông báo tin đến |
| `/langs` | Xem mã ngôn ngữ |
| `/me` | Xem cấu hình |
| `/help` | Hướng dẫn |

### Trả lời tin nhắn đến

1. Bật `/auto on`  
2. Khi có người nhắn bạn → Admin nhận bản dịch  
3. **Reply** tin thông báo đó bằng:
   - `/r en Câu trả lời`
   - `en: Câu trả lời`
   - hoặc chỉ gõ nội dung (dùng lang mặc định)

---

## Mã ngôn ngữ hay dùng

`vi` `en` `zh-CN` `ja` `ko` `ru` `th` `id` `fr` `de` `es` `ar` …

Alias: `zh`/`cn` → zh-CN, `jp` → ja, `kr` → ko

---

## Lưu ý bảo mật

- **Không chia sẻ** file `.env` và `*.session` — ai có session = vào được tài khoản Telegram của bạn.  
- Chỉ `ADMIN_ID` mới điều khiển được bot.  
- Dịch thuật dùng Google Translate (deep-translator), cần internet.  
- Userbot chạy bằng tài khoản cá nhân — dùng có trách nhiệm, tránh spam.

---

## Cấu trúc

```
telegram-admin-translate/
  bot.py           # bot chính
  config.py        # đọc .env
  translator.py    # dịch ngôn ngữ
  requirements.txt
  .env.example
  state.json       # tự tạo khi chạy (lang, auto, pending)
```
