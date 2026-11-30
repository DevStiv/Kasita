from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

def user_main_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="📡 Obtener", callback_data="u:get"), InlineKeyboardButton(text="🔍 Check", callback_data="u:check"))
    kb.row(InlineKeyboardButton(text="🦠 AppScan", callback_data="u:appscan"), InlineKeyboardButton(text="📥 Media", callback_data="u:media"))
    kb.row(InlineKeyboardButton(text="🕸 Dorks", callback_data="u:dorks"), InlineKeyboardButton(text="📊 Stats", callback_data="u:stats"))
    kb.row(InlineKeyboardButton(text="👤 Perfil", callback_data="u:profile"), InlineKeyboardButton(text="⚙️ Locales", callback_data="u:locale"))
    kb.row(InlineKeyboardButton(text="💳 Pagos / Planes", callback_data="u:billing"))
    return kb.as_markup()

def get_protocol_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="🌐 TODOS", callback_data="u:get_proto:all"), InlineKeyboardButton(text="HTTP", callback_data="u:get_proto:http"))
    kb.row(InlineKeyboardButton(text="SOCKS4", callback_data="u:get_proto:socks4"), InlineKeyboardButton(text="SOCKS5", callback_data="u:get_proto:socks5"))
    kb.row(InlineKeyboardButton(text="🔙 Volver", callback_data="u:home"))
    return kb.as_markup()

def get_quality_kb(protocol: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="⚡ Fast", callback_data=f"u:get_qual:{protocol}:fast"), InlineKeyboardButton(text="💎 Elite", callback_data=f"u:get_qual:{protocol}:elite"))
    kb.row(InlineKeyboardButton(text="🔙 Volver", callback_data="u:get"))
    return kb.as_markup()

def cancel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardBuilder().button(text="❌ Cancelar", callback_data="u:home").as_markup()

def locale_settings_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🇪🇸 ES", callback_data="loc:lang:es")
    kb.button(text="🇺🇸 EN", callback_data="loc:lang:en")
    kb.button(text="🇧🇷 PT", callback_data="loc:lang:pt")
    kb.row(InlineKeyboardButton(text="🌍 Zonas Horarias", callback_data="loc:tz_menu"))
    kb.row(InlineKeyboardButton(text="🔙 Volver", callback_data="u:home"))
    return kb.as_markup()

def timezones_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="UTC", callback_data="loc:tz:UTC")
    kb.button(text="America/La_Paz", callback_data="loc:tz:America/La_Paz")
    kb.row(InlineKeyboardButton(text="🔙 Volver", callback_data="u:locale"))
    return kb.as_markup()

def profile_billing_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🛒 Cripto USDT", callback_data="u:buy")
    kb.button(text="🎟 Canjear Código", callback_data="u:redeem")
    kb.row(InlineKeyboardButton(text="🔙 Volver", callback_data="u:home"))
    return kb.as_markup()

def admin_userinfo_kb(target_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="💎 Dar Pro", callback_data=f"uinfo:plan:pro:{target_id}"), InlineKeyboardButton(text="🆓 Dar Free", callback_data=f"uinfo:plan:free:{target_id}"))
    kb.row(InlineKeyboardButton(text="🔄 Reset Cuota", callback_data=f"uinfo:resetq:{target_id}"), InlineKeyboardButton(text="📡 Limpiar Leases", callback_data=f"uinfo:leases:{target_id}"))
    kb.row(InlineKeyboardButton(text="⛔ Ban", callback_data=f"uinfo:ban:{target_id}"), InlineKeyboardButton(text="✅ Unban", callback_data=f"uinfo:unban:{target_id}"))
    return kb.as_markup()

def owner_root_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🛡 Toggle Lockdown", callback_data="own:lockdown_toggle")
    kb.button(text="🧹 Purge Leases", callback_data="own:leases_purge")
    kb.button(text="👥 Staff List", callback_data="own:staff")
    kb.button(text="💾 Export JSON", callback_data="own:export:json")
    kb.adjust(2)
    return kb.as_markup()
