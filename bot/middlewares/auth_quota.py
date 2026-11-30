import time
from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

class AuthQuotaMiddleware(BaseMiddleware):
    async def __call__(self, handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]], event: TelegramObject, data: Dict[str, Any]) -> Any:
        user = data.get("event_from_user")
        if not user: return await handler(event, data)

        profile_service, settings, redis, bot = data["profile_service"], data["settings"], data["redis_client"], data["bot"]

        # 1. Check Owner Lockdown
        lockdown = await redis.get("system:owner_lockdown")
        if lockdown == b"1" and user.id not in settings.OWNER_IDS:
            msg = "⚠️ El sistema está en mantenimiento estricto (Lockdown)."
            if isinstance(event, Message): await event.answer(msg)
            elif isinstance(event, CallbackQuery): await event.answer("⚠️ Lockdown activo.", show_alert=True)
            return

        # 2. Check Force Join Channels
        if settings.FORCE_JOIN_CHANNELS:
            for channel in settings.FORCE_JOIN_CHANNELS:
                try:
                    member = await bot.get_chat_member(channel, user.id)
                    if member.status in ['left', 'kicked', 'restricted']:
                        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Únete al Canal", url=f"https://t.me/{channel.replace('@', '')}")]])
                        if isinstance(event, Message): await event.answer(f"Debes unirte a {channel} para usar el bot.", reply_markup=kb)
                        elif isinstance(event, CallbackQuery): await event.message.answer(f"Debes unirte a {channel}.", reply_markup=kb)
                        return
                except Exception: pass

        user_doc = await profile_service.get_or_create_user(user.id, user.username, user.full_name, user.language_code)

        # 3. Check Ban
        if user_doc.get("banned"):
            if isinstance(event, Message): await event.answer("⛔ Estás baneado del sistema.")
            elif isinstance(event, CallbackQuery): await event.answer("⛔ Cuenta baneada.", show_alert=True)
            return

        # 4. Antispam
        spam_key = f"antispam:{user.id}"
        if await redis.get(spam_key):
            if isinstance(event, CallbackQuery): await event.answer("⏳ Espera un momento antes de solicitar.", show_alert=False)
            return
        
        from config.plans import get_plan
        plan = get_plan(user_doc.get("plan", "free"))
        if plan.cooldown_seconds > 0: await redis.setex(spam_key, plan.cooldown_seconds, "1")

        # 5. Update activity
        await profile_service.users_col.update_one({"telegram_id": user.id}, {"$set": {"last_seen_at": time.time()}})

        # Inject details
        data["user_doc"] = user_doc
        data["role"] = user_doc.get("role", "user")
        data["is_admin"] = user.id in settings.ADMIN_IDS or user.id in settings.OWNER_IDS
        data["is_owner"] = user.id in settings.OWNER_IDS
        data["lang"] = user_doc.get("language", settings.DEFAULT_LANGUAGE)
        data["tz_name"] = user_doc.get("timezone", settings.DEFAULT_TIMEZONE)

        return await handler(event, data)
