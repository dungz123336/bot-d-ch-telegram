"""Dịch văn bản bằng Google Translate (deep-translator)."""

from deep_translator import GoogleTranslator

# Một số mã ngôn ngữ hay dùng
LANG_NAMES = {
    "vi": "Tiếng Việt",
    "en": "English",
    "zh-CN": "中文 (Giản thể)",
    "zh-TW": "中文 (Phồn thể)",
    "ja": "日本語",
    "ko": "한국어",
    "ru": "Русский",
    "th": "ไทย",
    "id": "Bahasa Indonesia",
    "ms": "Bahasa Melayu",
    "fr": "Français",
    "de": "Deutsch",
    "es": "Español",
    "pt": "Português",
    "ar": "العربية",
    "hi": "हिन्दी",
    "tr": "Türkçe",
    "it": "Italiano",
    "nl": "Nederlands",
    "pl": "Polski",
    "uk": "Українська",
    "tl": "Filipino",
    "my": "မြန်မာ",
    "km": "ខ្មែរ",
    "lo": "ລາວ",
}

# Alias tiện gõ
LANG_ALIASES = {
    "zh": "zh-CN",
    "cn": "zh-CN",
    "tw": "zh-TW",
    "jp": "ja",
    "kr": "ko",
    "vn": "vi",
    "eng": "en",
    "vie": "vi",
}


def normalize_lang(code: str) -> str:
    code = (code or "").strip().lower()
    if code in LANG_ALIASES:
        return LANG_ALIASES[code]
    # deep-translator dùng zh-CN / zh-TW (có chữ hoa)
    if code == "zh-cn":
        return "zh-CN"
    if code == "zh-tw":
        return "zh-TW"
    return code


def lang_label(code: str) -> str:
    code = normalize_lang(code)
    return LANG_NAMES.get(code, code)


def translate_text(text: str, target_lang: str, source_lang: str = "auto") -> str:
    """Dịch text sang target_lang. source_lang='auto' để tự nhận diện."""
    text = (text or "").strip()
    if not text:
        return ""

    target = normalize_lang(target_lang)
    source = "auto" if source_lang in (None, "", "auto") else normalize_lang(source_lang)

    # Cùng ngôn ngữ thì trả nguyên
    if source != "auto" and source == target:
        return text

    translator = GoogleTranslator(source=source, target=target)
    # Google giới hạn ~5000 ký tự / request
    if len(text) <= 4500:
        return translator.translate(text)

    chunks = []
    buf = ""
    for line in text.splitlines(keepends=True):
        if len(buf) + len(line) > 4500 and buf:
            chunks.append(translator.translate(buf))
            buf = line
        else:
            buf += line
    if buf:
        chunks.append(translator.translate(buf))
    return "".join(chunks)


def list_langs_text() -> str:
    lines = ["📚 Ngôn ngữ hỗ trợ (mã → tên):", ""]
    for code, name in LANG_NAMES.items():
        lines.append(f"  `{code}` — {name}")
    lines.append("")
    lines.append("Alias: zh/cn→zh-CN, jp→ja, kr→ko, vn→vi")
    return "\n".join(lines)
