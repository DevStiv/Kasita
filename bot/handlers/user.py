from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from bot.ui.theme import esc, progress_bar
from bot.ui.menus_text import USER_MAIN_MENU, SELECT_PROTOCOL, SELECT_QUALITY, PROFILE_TEXT, BILLING_TEXT
from bot.ui.all_keyboards import user_main_kb, get_protocol_kb, get_quality_kb, cancel_kb, locale_settings_kb, profile_billing_kb, timezones_kb
from bot.ui.device_adapter import DeviceDeliveryAdapter
from config.plans import get_plan
from i18n.translator import format_user_dt

router = Router()

class RedeemState(StatesGroup):
    waiting_for_code = State()

@router.message(CommandStart())
async def cmd_start(message: Message, user_doc: dict, profile_service):
    plan = get_plan(user_doc.get("plan", "free"))
    quota = profile_service.get_quota_status(user_doc)
    text = USER_MAIN_MENU.format(name=esc(message.from_user.first_name), plan_badge=plan.badge, used=quota["used"], total=quota["total"], bar=progress_bar(quota["used"], quota["total"]))
    await message.answer(text, reply_markup=user_main_kb(), parse_mode="HTML")

@router.callback_query(F.data == "u:home")
async def cb_home(call: CallbackQuery, user_doc: dict, profile_service, state: FSMContext):
    await state.clear()
    plan, quota = get_plan(user_doc.get("plan", "free")), profile_service.get_quota_status(user_doc)
    text = USER_MAIN_MENU.format(name=esc(call.from_user.first_name), plan_badge=plan.badge, used=quota["used"], total=quota["total"], bar=progress_bar(quota["used"], quota["total"]))
    await call.message.edit_text(text, reply_markup=user_main_kb(), parse_mode="HTML")

@router.callback_query(F.data == "u:get")
async def cb_get_proxies(call: CallbackQuery, user_doc: dict):
    await call.message.edit_text(SELECT_PROTOCOL.format(plan=get_plan(user_doc.get("plan", "free")).badge), reply_markup=get_protocol_kb(), parse_mode="HTML")

@router.callback_query(F.data.startswith("u:get_proto:"))
async def cb_get_protocol(call: CallbackQuery):
    await call.message.edit_text(SELECT_QUALITY.format(max_lat="Var"), reply_markup=get_quality_kb(call.data.split(":")[-1]), parse_mode="HTML")

@router.callback_query(F.data.startswith("u:get_qual:"))
async def cb_get_quality(call: CallbackQuery, user_doc: dict, pool_service):
    parts = call.data.split(":")
    await call.message.edit_text("⏳ Obteniendo proxies...", reply_markup=None)
    proxies, status = await pool_service.acquire_proxies(user_doc, protocol=parts[-2], quality=parts[-1], count=10)
    if status != "success" or not proxies: return await call.message.edit_text(f"❌ Error: {status}", reply_markup=cancel_kb())
    delivery = DeviceDeliveryAdapter.prepare_delivery(proxies, header=f"<b>✅ {len(proxies)} Proxies</b>")
    if delivery.mode == "document":
        await call.message.answer_document(delivery.file_content, caption=delivery.text_content, parse_mode="HTML", reply_markup=cancel_kb())
        await call.message.delete()
    else: await call.message.edit_text(delivery.text_content, reply_markup=cancel_kb(), parse_mode="HTML")

@router.callback_query(F.data == "u:profile")
async def cb_profile(call: CallbackQuery, user_doc: dict, tz_name: str, lang: str):
    plan = get_plan(user_doc.get("plan", "free"))
    expire = format_user_dt(user_doc.get("plan_expire_at"), tz_name) if user_doc.get("plan_expire_at") else "Nunca"
    text = PROFILE_TEXT.format(user_id=user_doc["telegram_id"], role=user_doc.get("role", "user"), lang=lang.upper(), tz=tz_name, plan_badge=plan.badge, expire=expire, max_lat=plan.max_latency_ms)
    await call.message.edit_text(text, reply_markup=profile_billing_kb(), parse_mode="HTML")

@router.callback_query(F.data == "u:locale")
async def cb_locale(call: CallbackQuery):
    await call.message.edit_text("⚙️ <b>Ajustes Regionales</b>\nElige tu idioma o zona horaria:", reply_markup=locale_settings_kb(), parse_mode="HTML")

@router.callback_query(F.data.startswith("loc:lang:"))
async def cb_lang(call: CallbackQuery, profile_service):
    await profile_service.set_language(call.from_user.id, call.data.split(":")[-1])
    await call.answer("Idioma actualizado. Regresa al inicio.", show_alert=True)

@router.callback_query(F.data == "loc:tz_menu")
async def cb_tz_menu(call: CallbackQuery):
    await call.message.edit_text("🌍 Elige tu Zona Horaria:", reply_markup=timezones_kb(), parse_mode="HTML")

@router.callback_query(F.data.startswith("loc:tz:"))
async def cb_tz(call: CallbackQuery, profile_service):
    await profile_service.set_timezone(call.from_user.id, call.data.split(":", 2)[-1])
    await call.answer("Zona horaria actualizada.", show_alert=True)

@router.callback_query(F.data == "u:billing")
async def cb_billing(call: CallbackQuery):
    await call.message.edit_text(BILLING_TEXT, reply_markup=profile_billing_kb(), parse_mode="HTML")

@router.callback_query(F.data == "u:buy")
async def cb_buy(call: CallbackQuery):
    await call.answer("Envíenos USDT (TRC20) a: TWalletXYZ123...", show_alert=True)

@router.callback_query(F.data == "u:redeem")
async def cb_redeem(call: CallbackQuery, state: FSMContext):
    await call.message.edit_text("🎟 Envía tu código de canje en el chat:", reply_markup=cancel_kb())
    await state.set_state(RedeemState.waiting_for_code)

@router.message(RedeemState.waiting_for_code, F.text)
async def process_redeem(message: Message, state: FSMContext, billing_service):
    res = await billing_service.redeem_key(message.from_user.id, message.text.strip())
    await state.clear()
    if res and res.get("success"): await message.answer(f"✅ ¡Plan {res['plan_name']} activado por {res['days']} días!")
    else: await message.answer("❌ Código inválido o agotado.", reply_markup=cancel_kb())

@router.callback_query(F.data == "u:stats")
async def cb_stats(call: CallbackQuery, user_doc: dict, inspector_service):
    leases = await inspector_service.count_user_leases(user_doc["telegram_id"])
    await call.answer(f"📊 Estadísticas\nProxies Reservados: {leases}\nRegistro activo desde: {user_doc.get('created_at')}", show_alert=True)
