import json
from datetime import datetime
from typing import Dict, Any

class CustomizationService:
    def __init__(self, mongo_db, redis_client):
        self.db = mongo_db
        self.redis = redis_client
        self.config_col = self.db["system_config"]
        self.cache_key = "customization:global"

    async def get_all(self) -> Dict[str, Any]:
        cached = await self.redis.get(self.cache_key)
        if cached:
            try: return json.loads(cached)
            except json.JSONDecodeError: pass

        doc = await self.config_col.find_one({"_id": "global_customization"})
        if not doc:
            doc = {"_id": "global_customization"}
            await self.config_col.insert_one(doc)

        doc.pop("_id", None)
        await self.redis.set(self.cache_key, json.dumps(doc), ex=3600)
        return doc

    async def update_section(self, section: str, data: Dict[str, Any], admin_id: int) -> bool:
        update_payload = {f"{section}.{k}": v for k, v in data.items()}
        update_payload["last_updated_by"] = admin_id
        update_payload["last_updated_at"] = datetime.utcnow()
        res = await self.config_col.update_one({"_id": "global_customization"}, {"$set": update_payload}, upsert=True)
        await self.redis.delete(self.cache_key)
        return res.modified_count > 0 or res.upserted_id is not None
        
    async def export_json(self) -> str:
        data = await self.get_all()
        return json.dumps(data, indent=4, default=str)

    async def import_json(self, raw_json: str, admin_id: int) -> bool:
        try:
            data = json.loads(raw_json)
        except json.JSONDecodeError: return False
        if not isinstance(data, dict): return False
        data.pop("_id", None)
        data["last_updated_by"] = admin_id
        data["last_updated_at"] = datetime.utcnow()
        await self.config_col.replace_one({"_id": "global_customization"}, data, upsert=True)
        await self.redis.delete(self.cache_key)
        return True
