from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from aiogram.filters import BaseFilter, Command
from bot.ui.all_keyboards import owner_root_kb

router = Router()

class IsOwnerFilter(BaseFilter):
    async def __call__(self, message: Message, is_owner: bool) -> bool: return is_owner

class IsOwnerCallback(BaseFilter):
    async def __call__(self, call: CallbackQuery, is_owner: bool) -> bool: return is_owner

@router.message(Command("owner"), IsOwnerFilter())
async def cmd_owner_home(message: Message):
    await message.answer("👑 <b>Panel de Control Root</b>", reply_markup=owner_root_kb(), parse_mode="HTML")

@router.callback_query(F.data == "own:lockdown_toggle", IsOwnerCallback())
async def cb_own_lockdown(call: CallbackQuery, redis_client):
    if await redis_client.get("system:owner_lockdown") == b"1":
        await redis_client.delete("system:owner_lockdown")
        await call.answer("✅ Lockdown DESACTIVADO.", show_alert=True)
    else:
        await redis_client.set("system:owner_lockdown", "1")
        await call.answer("🔴 Lockdown ACTIVADO.", show_alert=True)

@router.callback_query(F.data == "own:leases_purge", IsOwnerCallback())
async def cb_own_purge_leases(call: CallbackQuery, redis_client):
    keys = [k async for k in redis_client.scan_iter("lease:proxy:*")]
    if keys: await redis_client.delete(*keys)
    await call.answer(f"🧹 Purgados {len(keys)} leases.", show_alert=True)

@router.callback_query(F.data == "own:staff", IsOwnerCallback())
async def cb_own_staff(call: CallbackQuery, settings):
    await call.answer(f"Admins IDs: {settings.ADMIN_IDS}", show_alert=True)

@router.callback_query(F.data == "own:export:json", IsOwnerCallback())
async def cb_own_export_json(call: CallbackQuery, customization_service):
    await call.message.answer_document(BufferedInputFile((await customization_service.export_json()).encode('utf-8'), "global_customization.json"))
    await call.answer()
