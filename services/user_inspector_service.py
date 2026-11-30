import io
from typing import Dict, Any, Optional
from aiogram import Bot

class UserInspectorService:
    def __init__(self, mongo_db, redis_client, crypto, profile_service):
        self.db = mongo_db; self.redis = redis_client; self.crypto = crypto; self.profile = profile_service
        self.users_col = self.db["users"]

    async def find_user(self, query: str) -> Optional[Dict[str, Any]]:
        if query.isdigit(): return await self.users_col.find_one({"telegram_id": int(query)})
        return await self.users_col.find_one({"username": query.replace("@", "")})

    async def fetch_telegram_profile_photo(self, bot: Bot, user_id: int) -> Optional[bytes]:
        try:
            photos = await bot.get_user_profile_photos(user_id, limit=1)
            if photos.total_count > 0:
                file_id = photos.photos[0][-1].file_id
                file = await bot.get_file(file_id)
                mem = io.BytesIO()
                await bot.download_file(file.file_path, destination=mem)
                return mem.getvalue()
        except Exception: pass
        return None
        
    async def fetch_telegram_chat_details(self, bot: Bot, user_id: int) -> Dict[str, Any]:
        try:
            chat = await bot.get_chat(user_id)
            return {
                "bio": chat.bio or "N/A",
                "is_premium": chat.has_premium_custom_emoji or False,
                "first_name": chat.first_name,
                "username": chat.username
            }
        except Exception:
            return {"bio": "N/A", "is_premium": False, "first_name": "", "username": ""}

    async def count_user_leases(self, user_id: int) -> int:
        count = 0
        async for key in self.redis.scan_iter("lease:proxy:*"):
            val = await self.redis.get(key)
            if val and val.decode('utf-8') == str(user_id): count += 1
        return count

    async def release_user_leases(self, user_id: int) -> int:
        keys_to_delete = []
        async for key in self.redis.scan_iter("lease:proxy:*"):
            val = await self.redis.get(key)
            if val and val.decode('utf-8') == str(user_id): keys_to_delete.append(key)
        if keys_to_delete: await self.redis.delete(*keys_to_delete)
        return len(keys_to_delete)

    async def reset_user_daily_quota(self, user_id: int) -> bool:
        res = await self.users_col.update_one({"telegram_id": user_id}, {"$set": {"quota_used": 0}})
        return res.modified_count > 0
        
    async def build_full_dossier(self, bot: Bot, user_doc: Dict[str, Any], customization_plans: Optional[Dict]=None) -> Dict[str, Any]:
        uid = user_doc["telegram_id"]
        chat_info = await self.fetch_telegram_chat_details(bot, uid)
        leases = await self.count_user_leases(uid)
        quota = self.profile.get_quota_status(user_doc, customization_plans)
        
        from bot.ui.theme import esc
        from i18n.translator import format_user_dt
        
        return {
            "uid": uid,
            "username": esc(chat_info["username"] or "none"),
            "name": esc(chat_info["first_name"]),
            "bio": esc(chat_info["bio"]),
            "premium": "✅" if chat_info["is_premium"] else "❌",
            "plan": quota["plan_name"].upper(),
            "expire": format_user_dt(user_doc.get("plan_expire_at"), user_doc.get("timezone", "UTC")),
            "used": quota["used"],
            "total": quota["total"],
            "leases": leases,
            "banned": "🔴 SÍ" if user_doc.get("banned") else "🟢 NO"
        }
