import pytz
from datetime import datetime
from typing import Optional

SUPPORTED_LANGS = {"es": "🇪🇸 Español", "en": "🇺🇸 English", "pt": "🇧🇷 Português"}
QUICK_TIMEZONES = ["UTC", "America/La_Paz", "America/Argentina/Buenos_Aires", "America/Bogota", "America/Mexico_City", "America/New_York", "Europe/Madrid"]

_TRANSLATIONS = {
    "es": {"welcome": "Bienvenido al bot, {name}!", "unauthorized": "No tienes permiso para usar esta función.", "quota_exceeded": "Has excedido tu cuota diaria."},
    "en": {"welcome": "Welcome to the bot, {name}!", "unauthorized": "You do not have permission to use this feature.", "quota_exceeded": "You have exceeded your daily quota."},
    "pt": {"welcome": "Bem-vindo ao bot, {name}!", "unauthorized": "Você não tem permissão para usar este recurso.", "quota_exceeded": "Você excedeu sua cota diária."}
}

def detect_language(tg_lang_code: Optional[str], default: str = "es") -> str:
    if not tg_lang_code: return default
    base_lang = tg_lang_code.split("-")[0].lower()
    return base_lang if base_lang in SUPPORTED_LANGS else default

def is_valid_timezone(tz_name: str) -> bool:
    return tz_name in pytz.all_timezones

def format_user_dt(dt: Optional[datetime], tz_name: str = "UTC", fmt: str = "%d/%m/%Y %H:%M") -> str:
    if not dt: return "N/A"
    try: user_tz = pytz.timezone(tz_name)
    except pytz.UnknownTimeZoneError: user_tz = pytz.UTC
    if dt.tzinfo is None: dt = pytz.UTC.localize(dt)
    return dt.astimezone(user_tz).strftime(fmt)

def t(lang: str, key: str, **kwargs) -> str:
    safe_lang = lang if lang in _TRANSLATIONS else "es"
    text = _TRANSLATIONS[safe_lang].get(key, _TRANSLATIONS["es"].get(key, key))
    if kwargs:
        try: return text.format(**kwargs)
        except KeyError: return text
    return text
