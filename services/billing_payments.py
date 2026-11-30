import secrets
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

class BillingPaymentService:
    def __init__(self, mongo_db, crypto, profile_service, currency: str = "USDT"):
        self.db = mongo_db
        self.crypto = crypto
        self.profile = profile_service
        self.currency = currency
        self.orders_col = self.db["billing_orders"]
        self.keys_col = self.db["redeem_keys"]
        self.users_col = self.db["users"]

    async def create_order(self, user_id: int, plan_name: str, days: int, amount: float, mode: str = "manual", reference: str = "") -> str:
        order_doc = {
            "telegram_id": user_id, "plan_name": plan_name, "days": days, "amount": amount,
            "currency": self.currency, "mode": mode, "reference": reference, "status": "pending",
            "created_at": datetime.utcnow(), "updated_at": datetime.utcnow(), "approved_by": None
        }
        res = await self.orders_col.insert_one(order_doc)
        return str(res.inserted_id)

    async def approve_order(self, order_id: str, admin_id: int) -> bool:
        from bson import ObjectId
        try: oid = ObjectId(order_id)
        except Exception: return False

        order = await self.orders_col.find_one({"_id": oid})
        if not order or order.get("status") != "pending": return True 

        user_id = order["telegram_id"]
        plan_name = order["plan_name"]
        days = order["days"]

        user_doc = await self.users_col.find_one({"telegram_id": user_id})
        now = datetime.utcnow()
        if user_doc and user_doc.get("plan") == plan_name and user_doc.get("plan_expire_at") and user_doc["plan_expire_at"] > now:
            new_expire_at = user_doc["plan_expire_at"] + timedelta(days=days)
        else:
            new_expire_at = now + timedelta(days=days)

        await self.users_col.update_one(
            {"telegram_id": user_id},
            {"$set": {"plan": plan_name, "plan_expire_at": new_expire_at, "quota_used": 0, "bonus_quota": 0, "quota_reset_at": now + timedelta(days=1)}}
        )
        await self.orders_col.update_one({"_id": oid}, {"$set": {"status": "approved", "updated_at": now, "approved_by": admin_id}})
        return True
        
    async def reject_order(self, order_id: str, admin_id: int, reason: str = "") -> bool:
        from bson import ObjectId
        try: oid = ObjectId(order_id)
        except Exception: return False
        res = await self.orders_col.update_one(
            {"_id": oid, "status": "pending"},
            {"$set": {"status": "rejected", "reject_reason": reason, "updated_at": datetime.utcnow(), "approved_by": admin_id}}
        )
        return res.modified_count > 0

    async def create_redeem_key(self, plan_name: str, days: int, max_uses: int = 1, admin_id: int = 0) -> str:
        code_str = f"NEXUS-{secrets.token_hex(8).upper()}"
        key_doc = {
            "code": code_str, "plan_name": plan_name, "days": days, "max_uses": max_uses,
            "uses_count": 0, "created_by": admin_id, "created_at": datetime.utcnow(), "used_by": []
        }
        await self.keys_col.insert_one(key_doc)
        return code_str

    async def redeem_key(self, user_id: int, code_str: str) -> Optional[Dict[str, Any]]:
        key_doc = await self.keys_col.find_one({"code": code_str})
        if not key_doc: return None
        if key_doc["uses_count"] >= key_doc["max_uses"]: return {"error": "key_exhausted"}
        if user_id in key_doc.get("used_by", []): return {"error": "already_used"}

        updated = await self.keys_col.update_one(
            {"_id": key_doc["_id"], "uses_count": {"$lt": key_doc["max_uses"]}},
            {"$inc": {"uses_count": 1}, "$push": {"used_by": user_id}}
        )
        if updated.modified_count == 0: return {"error": "concurrent_exhausted"}

        plan_name = key_doc["plan_name"]
        days = key_doc["days"]
        now = datetime.utcnow()

        user_doc = await self.users_col.find_one({"telegram_id": user_id})
        if user_doc and user_doc.get("plan") == plan_name and user_doc.get("plan_expire_at") and user_doc["plan_expire_at"] > now:
            new_expire_at = user_doc["plan_expire_at"] + timedelta(days=days)
        else:
            new_expire_at = now + timedelta(days=days)

        await self.users_col.update_one(
            {"telegram_id": user_id},
            {"$set": {"plan": plan_name, "plan_expire_at": new_expire_at, "quota_used": 0, "bonus_quota": 0, "quota_reset_at": now + timedelta(days=1)}}
        )
        return {"success": True, "plan_name": plan_name, "days": days}
