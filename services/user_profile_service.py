from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from config.plans import get_plan

class UserProfileService:
    def __init__(self, mongo_db, redis_client, crypto, default_lang="es", default_tz="UTC"):
        self.db = mongo_db
        self.redis = redis_client
        self.crypto = crypto
        self.default_lang = default_lang
        self.default_tz = default_tz
        self.users_col = self.db["users"]
        self.deliveries_col = self.db["deliveries"]

    async def get_or_create_user(self, telegram_id: int, username: Optional[str] = None, 
                                 full_name: Optional[str] = None, tg_language_code: Optional[str] = None) -> Dict[str, Any]:
        user_doc = await self.users_col.find_one({"telegram_id": telegram_id})
        if user_doc:
            update_fields = {}
            if username and user_doc.get("username") != username: update_fields["username"] = username
            if full_name and user_doc.get("full_name") != full_name: update_fields["full_name"] = full_name
            if update_fields:
                await self.users_col.update_one({"telegram_id": telegram_id}, {"$set": update_fields})
                user_doc.update(update_fields)
            return user_doc

        from i18n.translator import detect_language
        lang = detect_language(tg_language_code, self.default_lang)
        
        new_user = {
            "telegram_id": telegram_id, "username": username, "full_name": full_name,
            "language": lang, "timezone": self.default_tz, "role": "user", "plan": "free",
            "plan_expire_at": None, "quota_used": 0, "quota_reset_at": datetime.utcnow() + timedelta(days=1),
            "bonus_quota": 0, "banned": False, "ban_reason": "", "created_at": datetime.utcnow()
        }
        await self.users_col.insert_one(new_user)
        return new_user

    async def set_language(self, user_id: int, lang: str) -> bool:
        res = await self.users_col.update_one({"telegram_id": user_id}, {"$set": {"language": lang}})
        return res.modified_count > 0

    async def set_timezone(self, user_id: int, tz_name: str) -> bool:
        res = await self.users_col.update_one({"telegram_id": user_id}, {"$set": {"timezone": tz_name}})
        return res.modified_count > 0

    def get_quota_status(self, user_doc: Dict[str, Any], customization_plans: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        plan_name = user_doc.get("plan", "free")
        plan_config = get_plan(plan_name)
        base_quota = plan_config.daily_quota
        total_allowance = base_quota + user_doc.get("bonus_quota", 0)
        used = user_doc.get("quota_used", 0)
        reset_time = user_doc.get("quota_reset_at")
        
        if reset_time and datetime.utcnow() > reset_time:
            used = 0 
            
        remaining = max(0, total_allowance - used)
        return {
            "plan_name": plan_name, "total": total_allowance, "used": used,
            "remaining": remaining, "reset_at": reset_time
        }

    async def consume_quota(self, user_id: int, amount: int, user_doc: Optional[Dict[str, Any]] = None, customization_plans: Optional[Dict[str, Any]] = None) -> bool:
        if not user_doc:
            user_doc = await self.users_col.find_one({"telegram_id": user_id})
            if not user_doc: return False

        now = datetime.utcnow()
        reset_at = user_doc.get("quota_reset_at", now)
        used = user_doc.get("quota_used", 0)
        
        if now > reset_at:
            used = 0
            reset_at = now + timedelta(days=1)

        status = self.get_quota_status(user_doc, customization_plans)
        if status["remaining"] < amount: return False

        await self.users_col.update_one(
            {"telegram_id": user_id},
            {"$set": {"quota_used": used + amount, "quota_reset_at": reset_at}}
        )
        return True

    async def set_user_plan(self, target_user_id: int, plan_name: str, days: int, actor_id: int) -> bool:
        expire_at = datetime.utcnow() + timedelta(days=days) if days > 0 else None
        res = await self.users_col.update_one(
            {"telegram_id": target_user_id},
            {"$set": {"plan": plan_name, "plan_expire_at": expire_at, "quota_used": 0, "bonus_quota": 0, "quota_reset_at": datetime.utcnow() + timedelta(days=1)}}
        )
        return res.modified_count > 0

    async def set_ban_status(self, target_user_id: int, banned: bool, reason: str = "", actor_id: int = 0) -> bool:
        res = await self.users_col.update_one(
            {"telegram_id": target_user_id},
            {"$set": {"banned": banned, "ban_reason": reason if banned else ""}}
        )
        return res.modified_count > 0

    async def record_delivery(self, user_id: int, proxies: List[str], filters: Dict[str, Any]) -> str:
        enc = self.crypto.encrypt_json(proxies, aad=str(user_id))
        res = await self.deliveries_col.insert_one({
            "telegram_id": user_id, "filters": filters, "count": len(proxies),
            "proxies_enc": enc, "delivered_at": datetime.utcnow()
        })
        return str(res.inserted_id)

    async def get_recent_deliveries(self, user_id: int, limit: int = 5) -> List[Dict[str, Any]]:
        cursor = self.deliveries_col.find({"telegram_id": user_id}).sort("delivered_at", -1).limit(limit)
        deliveries = []
        async for doc in cursor:
            try: doc["proxies_decrypted"] = self.crypto.decrypt_json(doc["proxies_enc"], aad=str(user_id))
            except Exception: doc["proxies_decrypted"] = []
            deliveries.append(doc)
        return deliveries
