"""
Telegram Personal Translate Bot (Userbot)
=========================================
Chạy trên ĐÚNG tài khoản Telegram bạn dùng để chat (OWNER_ID).

Luồng chính:
  1) Người khác nhắn EN / Trung / ... → bot dịch sang tiếng Việt (Saved Messages)
  2) Bạn gõ trong chat:  en: Xin chào   → bot gửi bản English cho họ
  3) Lệnh cấu hình gõ trong "Tin nhắn đã lưu" (Saved Messages)

Cú pháp gửi nhanh trong mọi chat riêng:
  en: nội dung tiếng Việt
  zh: nội dung
  ja: nội dung
  .en nội dung
  /t en nội dung
"""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path

from telethon import TelegramClient, events
from telethon.tl.types import User

import config
from translator import lang_label, list_langs_text, normalize_lang, translate_text

STATE_FILE = Path(__file__).resolve().parent / "state.json"

# en: text  |  zh-CN: text  |  .en text  |  /t en text
OUTGOING_PATTERNS = [
    re.compile(
        r"^([a-zA-Z]{2,3}(?:-[a-zA-Z]{2,4})?)\s*[:：]\s*(.+)$",
        re.S,
    ),
    re.compile(
        r"^\.([a-zA-Z]{2,3}(?:-[a-zA-Z]{2,4})?)\s+(.+)$",
        re.S,
    ),
    re.compile(
        r"^/t(?:ranslate)?(?:@\w+)?\s+([a-zA-Z]{2,3}(?:-[a-zA-Z]{2,4})?)\s+(.+)$",
        re.I | re.S,
    ),
]

HELP_TEXT = """
🤖 **Bot dịch cá nhân** — hướng dẫn

Bạn đang chat bằng **chính tài khoản này**. Bot giúp dịch 2 chiều.

━━━━━━━━━━━━━━━━
**1) Người khác nhắn bạn** (EN, Trung, …)
→ Bot tự dịch sang **tiếng Việt** và gửi vào **Tin nhắn đã lưu**
(bật/tắt: `/auto on` | `/auto off`)

━━━━━━━━━━━━━━━━
**2) Bạn muốn gửi tin đã dịch cho họ**
Trong chat với người đó, gõ:

`en: Xin chào, bạn khỏe không?`
`zh: Cảm ơn bạn rất nhiều`
`ja: Mai mình nói chuyện tiếp`
`.en Nội dung`
`/t en Nội dung`

Bot sẽ:
• Dịch nội dung
• Xóa dòng lệnh của bạn
• Gửi bản dịch cho người kia (họ chỉ thấy bản dịch)

━━━━━━━━━━━━━━━━
**3) Lệnh cấu hình** (gõ trong **Tin nhắn đã lưu**)

• `/help` — hướng dẫn
• `/lang en` — ngôn ngữ gửi mặc định
• `/auto on` | `/auto off` — bật/tắt dịch tin đến
• `/mode saved` | `chat` | `both` — chỗ hiện bản dịch tin đến
• `/dich en Xin chào` — chỉ dịch, không gửi
• `/send @user en Nội dung` — gửi cho ai đó từ đây
• `/langs` — danh sách mã ngôn ngữ
• `/me` — xem cấu hình

Mã hay dùng: `en` `zh`/`zh-CN` `ja` `ko` `ru` `th` `id` `vi` `fr` `de`
""".strip()


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            data.setdefault("default_lang", config.DEFAULT_LANG)
            data.setdefault("auto_notify", True)
            data.setdefault("incoming_mode", config.INCOMING_MODE)
            data.setdefault("pending_replies", {})
            return data
        except Exception:
            pass
    return {
        "default_lang": config.DEFAULT_LANG,
        "auto_notify": True,
        "incoming_mode": config.INCOMING_MODE,
        "pending_replies": {},
    }


def save_state(state: dict) -> None:
    pending = state.get("pending_replies", {})
    if len(pending) > 100:
        keys = sorted(pending.keys(), key=lambda k: int(k))[-100:]
        state["pending_replies"] = {k: pending[k] for k in keys}
    STATE_FILE.write_text(
        json.dumps(state, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


state = load_state()
client = TelegramClient(config.SESSION_PATH, config.API_ID, config.API_HASH)
ME_ID: int | None = None


def parse_outgoing_translate(text: str) -> tuple[str, str] | None:
    text = (text or "").strip()
    if not text:
        return None
    for pat in OUTGOING_PATTERNS:
        m = pat.match(text)
        if m:
            return normalize_lang(m.group(1)), m.group(2).strip()
    return None


def parse_send_args(text: str) -> tuple[str | None, str | None, str | None]:
    body = re.sub(r"^/(?:send|gửi|gui)(@\w+)?\s*", "", text, flags=re.I).strip()
    if not body:
        return None, None, None
    parts = body.split(None, 2)
    if len(parts) < 2:
        return None, None, None
    target = parts[0]
    maybe_lang = normalize_lang(parts[1])
    known = len(parts[1]) <= 7 and re.fullmatch(
        r"[a-zA-Z]{2,3}(-[a-zA-Z]{2,4})?", parts[1]
    )
    if len(parts) >= 3 and known:
        return target, maybe_lang, parts[2]
    if len(parts) == 2 and known:
        return target, maybe_lang, None
    return target, None, body[len(target) :].strip()


def parse_dich_args(text: str) -> tuple[str | None, str | None]:
    body = re.sub(r"^/(?:dich|dịch|translate)(@\w+)?\s*", "", text, flags=re.I).strip()
    if not body:
        return None, None
    parts = body.split(None, 1)
    if len(parts) < 2:
        return None, None
    return normalize_lang(parts[0]), parts[1]


def parse_reply_body(text: str) -> tuple[str | None, str]:
    text = (text or "").strip()
    m = re.match(r"^/r(?:eply)?(?:@\w+)?\s+(\S+)\s+(.+)$", text, flags=re.I | re.S)
    if m:
        return normalize_lang(m.group(1)), m.group(2).strip()
    m = re.match(
        r"^([a-zA-Z]{2,3}(?:-[a-zA-Z]{2,4})?)\s*[:：]\s*(.+)$", text, flags=re.S
    )
    if m:
        return normalize_lang(m.group(1)), m.group(2).strip()
    return None, text


async def resolve_target(raw: str):
    raw = raw.strip()
    if raw.startswith("https://t.me/"):
        raw = raw.replace("https://t.me/", "@")
    if raw.startswith("t.me/"):
        raw = "@" + raw[5:]
    return await client.get_entity(raw)


async def format_entity_name(entity) -> str:
    if isinstance(entity, User):
        name = " ".join(
            filter(None, [entity.first_name, entity.last_name])
        ).strip()
        uname = f" @{entity.username}" if entity.username else ""
        return f"**{name}**{uname} (`{entity.id}`)"
    title = getattr(entity, "title", None) or str(entity.id)
    return f"**{title}** (`{entity.id}`)"


def is_saved_messages(event) -> bool:
    """Chat với chính mình = Tin nhắn đã lưu."""
    return bool(ME_ID and event.is_private and event.chat_id == ME_ID)


# ---------------------------------------------------------------------------
# TIN BẠN GỬI ĐI — dịch nhanh trong chat với người khác
# ---------------------------------------------------------------------------

@client.on(events.NewMessage(outgoing=True))
async def on_outgoing(event: events.NewMessage.Event):
    text = (event.raw_text or "").strip()
    if not text:
        return

    # 1) Lệnh cấu hình trong Saved Messages
    if is_saved_messages(event):
        # Reply trả lời nhanh từ thông báo tin đến
        if event.is_reply:
            reply_msg = await event.get_reply_message()
            if reply_msg and str(reply_msg.id) in state.get("pending_replies", {}):
                await handle_quick_reply(event, reply_msg, text)
                return
        if await handle_command(event, text):
            return
        return

    # 2) Trong chat riêng với người khác: en: ...
    if not event.is_private:
        return

    parsed = parse_outgoing_translate(text)
    if not parsed:
        return

    lang, message = parsed
    if not message:
        return

    try:
        translated = translate_text(message, lang)
    except Exception as e:
        await event.reply(f"❌ Lỗi dịch: `{e}`")
        return

    try:
        if config.DELETE_COMMAND:
            await event.delete()
            await client.send_message(event.chat_id, translated)
        else:
            await event.edit(translated)
    except Exception:
        # Không xóa/sửa được → gửi thêm bản dịch
        try:
            await client.send_message(event.chat_id, translated)
        except Exception as e:
            print(f"[!] Gửi bản dịch thất bại: {e}")


# ---------------------------------------------------------------------------
# TIN NGƯỜI KHÁC GỬI ĐẾN — tự dịch
# ---------------------------------------------------------------------------

@client.on(events.NewMessage(incoming=True))
async def on_incoming(event: events.NewMessage.Event):
    if not state.get("auto_notify", True):
        return
    if not event.is_private:
        return
    if event.sender_id is None or ME_ID is None:
        return
    if int(event.sender_id) == int(ME_ID):
        return

    text = (event.raw_text or "").strip()
    if not text and not event.media:
        return

    sender = await event.get_sender()
    name = (
        " ".join(
            filter(
                None,
                [
                    getattr(sender, "first_name", None),
                    getattr(sender, "last_name", None),
                ],
            )
        ).strip()
        or "Unknown"
    )
    uname = f"@{sender.username}" if getattr(sender, "username", None) else "—"

    preview = text if text else "[media / sticker / file]"
    translated = None
    if text:
        try:
            translated = translate_text(text, config.READ_LANG)
        except Exception as e:
            translated = f"(lỗi dịch: {e})"

    mode = (state.get("incoming_mode") or "saved").lower()

    # Hiện trong chat (người kia có thể thấy)
    if mode in ("chat", "both") and translated and translated != preview:
        note = f"🌐 [{config.READ_LANG}] {translated}"
        try:
            await event.reply(note)
        except Exception as e:
            print(f"[!] Reply dịch trong chat lỗi: {e}")

    # Gửi vào Saved Messages (chỉ bạn thấy)
    if mode in ("saved", "both"):
        body = (
            f"📩 **Tin đến — đã dịch**\n"
            f"👤 {name} ({uname})\n"
            f"🆔 `{event.sender_id}`\n\n"
            f"**Gốc:**\n{preview}\n"
        )
        if translated and translated != preview:
            body += f"\n**Dịch → {config.READ_LANG}:**\n{translated}\n"
        body += (
            "\n↩️ **Cách trả lời:**\n"
            "• Vào chat với họ, gõ: `en: Câu trả lời của bạn`\n"
            "• Hoặc **reply tin này**: `en: Câu trả lời` / `/r en Câu trả lời`"
        )
        try:
            sent = await client.send_message("me", body)
            state.setdefault("pending_replies", {})[str(sent.id)] = {
                "chat_id": event.chat_id,
                "sender_id": event.sender_id,
                "sender_name": f"{name} ({uname})",
                "original_msg_id": event.id,
            }
            save_state(state)
        except Exception as e:
            print(f"[!] Không gửi được vào Saved Messages: {e}")


# ---------------------------------------------------------------------------
# Lệnh trong Saved Messages
# ---------------------------------------------------------------------------

async def handle_command(event, text: str) -> bool:
    """Xử lý lệnh. True nếu đã xử lý."""
    lower = text.lower().strip()

    if lower in ("/help", "/start", "help", "hướng dẫn"):
        await event.reply(HELP_TEXT)
        return True

    if lower in ("/langs", "/languages", "/ngonngu"):
        await event.reply(list_langs_text())
        return True

    if lower.startswith("/me") or lower in ("/status", "/config"):
        await event.reply(
            "⚙️ **Cấu hình**\n"
            f"• Tài khoản: `{ME_ID}`\n"
            f"• Ngôn ngữ ĐỌC (tin đến): `{config.READ_LANG}`\n"
            f"• Ngôn ngữ GỬI mặc định: `{state['default_lang']}` "
            f"({lang_label(state['default_lang'])})\n"
            f"• Auto dịch tin đến: `{'BẬT' if state.get('auto_notify') else 'TẮT'}`\n"
            f"• Mode tin đến: `{state.get('incoming_mode', 'saved')}`"
        )
        return True

    if lower.startswith("/lang"):
        parts = text.split(None, 1)
        if len(parts) < 2:
            await event.reply(
                f"Ngôn ngữ gửi mặc định: `{state['default_lang']}`\n"
                f"Đặt mới: `/lang en`"
            )
            return True
        lang = normalize_lang(parts[1])
        state["default_lang"] = lang
        save_state(state)
        await event.reply(f"✅ Ngôn ngữ gửi mặc định = `{lang}` ({lang_label(lang)})")
        return True

    if lower.startswith("/auto"):
        parts = text.split()
        if len(parts) < 2 or parts[1].lower() not in (
            "on",
            "off",
            "1",
            "0",
            "bật",
            "tắt",
        ):
            await event.reply("Dùng: `/auto on` hoặc `/auto off`")
            return True
        on = parts[1].lower() in ("on", "1", "bật")
        state["auto_notify"] = on
        save_state(state)
        await event.reply(f"✅ Tự dịch tin đến: **{'BẬT' if on else 'TẮT'}**")
        return True

    if lower.startswith("/mode"):
        parts = text.split()
        if len(parts) < 2 or parts[1].lower() not in ("saved", "chat", "both"):
            await event.reply(
                "Dùng: `/mode saved` | `/mode chat` | `/mode both`\n"
                "• `saved` — chỉ Tin nhắn đã lưu (khuyên dùng)\n"
                "• `chat` — reply ngay trong chat (người kia thấy dòng dịch)\n"
                "• `both` — cả hai"
            )
            return True
        state["incoming_mode"] = parts[1].lower()
        save_state(state)
        await event.reply(f"✅ Mode tin đến = `{state['incoming_mode']}`")
        return True

    if lower.startswith("/send") or lower.startswith("/gửi") or lower.startswith("/gui"):
        await handle_send(event, text)
        return True

    if (
        lower.startswith("/dich")
        or lower.startswith("/dịch")
        or lower.startswith("/translate")
    ):
        await handle_dich(event, text)
        return True

    if lower.startswith("/r ") or lower.startswith("/reply"):
        await event.reply(
            "⚠️ Reply **vào tin thông báo** rồi gõ:\n"
            "`en: Nội dung` hoặc `/r en Nội dung`\n"
            "Hoặc vào chat với họ gõ: `en: Nội dung`"
        )
        return True

    if text.startswith("/"):
        await event.reply("❓ Lệnh không nhận ra. Gõ `/help`")
        return True

    return False


async def handle_send(event, text: str):
    target_raw, lang, message = parse_send_args(text)
    if not target_raw or not message:
        await event.reply(
            "❌ `/send <người_nhận> <ngôn_ngữ> <nội_dung>`\n"
            "Ví dụ: `/send @username en Xin chào`"
        )
        return
    lang = lang or state.get("default_lang") or config.DEFAULT_LANG
    try:
        target = await resolve_target(target_raw)
    except Exception as e:
        await event.reply(f"❌ Không tìm thấy `{target_raw}`:\n`{e}`")
        return
    status = await event.reply(f"⏳ Dịch → `{lang}`...")
    try:
        translated = translate_text(message, lang)
        await client.send_message(target, translated)
        name = await format_entity_name(target)
        await status.edit(
            f"✅ Đã gửi → {name}\n"
            f"🌐 `{lang}` ({lang_label(lang)})\n\n"
            f"**Gốc:** {message}\n\n**Đã gửi:** {translated}"
        )
    except Exception as e:
        await status.edit(f"❌ Lỗi: `{e}`")


async def handle_dich(event, text: str):
    lang, message = parse_dich_args(text)
    if not lang or not message:
        await event.reply("❌ `/dich <ngôn_ngữ> <nội_dung>`")
        return
    status = await event.reply(f"⏳ Dịch → `{lang}`...")
    try:
        translated = translate_text(message, lang)
        await status.edit(
            f"🌐 **`{lang}`** ({lang_label(lang)}):\n\n{translated}\n\n"
            f"_Gốc:_ {message}"
        )
    except Exception as e:
        await status.edit(f"❌ Lỗi: `{e}`")


async def handle_quick_reply(event, notify_msg, text: str):
    info = state["pending_replies"].get(str(notify_msg.id))
    if not info:
        await event.reply("❌ Hết thông tin người gửi cho tin này.")
        return
    lang, message = parse_reply_body(text)
    if not message:
        await event.reply("❌ Nội dung trống.")
        return
    lang = lang or state.get("default_lang") or config.DEFAULT_LANG
    status = await event.reply(f"⏳ Dịch → `{lang}` và gửi...")
    try:
        translated = translate_text(message, lang)
        await client.send_message(info["chat_id"], translated)
        await status.edit(
            f"✅ Đã trả lời {info.get('sender_name', '')}\n"
            f"🌐 `{lang}`\n\n**Gốc:** {message}\n**Đã gửi:** {translated}"
        )
    except Exception as e:
        await status.edit(f"❌ Lỗi: `{e}`")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

async def main():
    global ME_ID
    await client.start()
    me = await client.get_me()
    ME_ID = me.id

    print("=" * 54)
    print("  Telegram Personal Translate Bot")
    print("=" * 54)
    print(f"[+] Đăng nhập: {me.first_name} (@{me.username}) id={me.id}")
    if int(me.id) != int(config.OWNER_ID):
        print(
            f"[!] CẢNH BÁO: .env OWNER_ID={config.OWNER_ID} "
            f"khác acc đang login ({me.id})."
        )
        print("    Hãy login đúng acc bạn dùng để chat, hoặc sửa OWNER_ID.")
    else:
        print(f"[+] Đúng tài khoản chat: {me.id}")
    print(f"[+] Đọc tin đến → {config.READ_LANG}")
    print(f"[+] Gửi mặc định → {state.get('default_lang')}")
    print(f"[+] Auto dịch: {state.get('auto_notify')} | mode={state.get('incoming_mode')}")
    print("-" * 54)
    print("Cách dùng:")
    print("  • Người khác nhắn bạn → xem bản dịch trong Tin nhắn đã lưu")
    print("  • Trong chat với họ gõ:  en: Xin chào các bạn")
    print("  • Gõ /help trong Tin nhắn đã lưu")
    print("Ctrl+C để dừng.")
    print("=" * 54)

    # Gửi hướng dẫn 1 lần vào Saved Messages khi start
    try:
        await client.send_message(
            "me",
            "✅ **Bot dịch đã bật** trên tài khoản này.\n\n"
            "• Người khác nhắn EN/Trung/… → xem dịch tại đây\n"
            "• Chat với họ, gõ: `en: Nội dung tiếng Việt`\n"
            "• Gõ `/help` để xem đầy đủ",
        )
    except Exception:
        pass

    await client.run_until_disconnected()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[+] Đã dừng bot.")
