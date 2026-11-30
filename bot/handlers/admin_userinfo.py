from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from aiogram.filters import BaseFilter
from bot.ui.menus_text import ADMIN_USERINFO
from bot.ui.all_keyboards import admin_userinfo_kb

router = Router()

class IsAdminFilter(BaseFilter):
    async def __call__(self, message: Message, is_admin: bool) -> bool: return is_admin

class IsAdminCallback(BaseFilter):
    async def __call__(self, call: CallbackQuery, is_admin: bool) -> bool: return is_admin

@router.message(F.text.startswith("/uinfo "), IsAdminFilter()) 
async def cmd_uinfo_search(message: Message, inspector_service, bot):
    doc = await inspector_service.find_user(message.text.split(" ", 1)[1].strip())
    if not doc: return await message.answer("❌ No encontrado.")
        
    dossier = await inspector_service.build_full_dossier(bot, doc)
    text = ADMIN_USERINFO.format(**dossier)
    photo_bytes = await inspector_service.fetch_telegram_profile_photo(bot, doc["telegram_id"])
    kb = admin_userinfo_kb(doc["telegram_id"])
    
    if photo_bytes: await message.answer_photo(BufferedInputFile(photo_bytes, "profile.jpg"), caption=text, reply_markup=kb, parse_mode="HTML")
    else: await message.answer(text, reply_markup=kb, parse_mode="HTML")

@router.callback_query(F.data.startswith("uinfo:plan:"), IsAdminCallback())
async def cb_admin_set_plan(call: CallbackQuery, profile_service):
    parts = call.data.split(":")
    await profile_service.set_user_plan(int(parts[3]), parts[2], days=30, actor_id=call.from_user.id)
    await call.answer(f"✅ Plan asignado", show_alert=True)

@router.callback_query(F.data.startswith("uinfo:leases:"), IsAdminCallback())
async def cb_admin_clear_leases(call: CallbackQuery, inspector_service):
    cleared = await inspector_service.release_user_leases(int(call.data.split(":")[-1]))
    await call.answer(f"✅ {cleared} leases limpios.", show_alert=True)

@router.callback_query(F.data.startswith("uinfo:resetq:"), IsAdminCallback())
async def cb_admin_reset_quota(call: CallbackQuery, inspector_service):
    await inspector_service.reset_user_daily_quota(int(call.data.split(":")[-1]))
    await call.answer("✅ Cuota reiniciada.", show_alert=True)

@router.callback_query(F.data.startswith("uinfo:ban:"), IsAdminCallback())
async def cb_admin_ban(call: CallbackQuery, profile_service):
    await profile_service.set_ban_status(int(call.data.split(":")[-1]), True, "Admin", call.from_user.id)
    await call.answer("⛔ Baneado.", show_alert=True)

@router.callback_query(F.data.startswith("uinfo:unban:"), IsAdminCallback())
async def cb_admin_unban(call: CallbackQuery, profile_service):
    await profile_service.set_ban_status(int(call.data.split(":")[-1]), False, actor_id=call.from_user.id)
    await call.answer("✅ Desbaneado.", show_alert=True)
