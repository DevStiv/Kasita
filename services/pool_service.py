import time
from typing import Optional, Dict, Any, List, Tuple
from config.plans import get_plan

class PoolService:
    def __init__(self, mongo_db, redis_client, crypto, profile_service):
        self.db = mongo_db
        self.redis = redis_client
        self.crypto = crypto
        self.profile = profile_service
        self.pool_col = self.db["proxies"]
        
        # Script Lua para atomicidad en la adquisición del lease
        self._acquire_lua = """
        local key = KEYS[1]
        local user = ARGV[1]
        local ttl = tonumber(ARGV[2])
        if redis.call("EXISTS", key) == 0 then
            redis.call("SETEX", key, ttl, user)
            return 1
        end
        return 0
        """

    async def get_pool_summary(self) -> Dict[str, int]:
        pipeline = [{"$match": {"status": "alive"}}, {"$group": {"_id": "$protocol", "count": {"$sum": 1}}}]
        cursor = self.pool_col.aggregate(pipeline)
        summary = {"total": 0, "http": 0, "https": 0, "socks4": 0, "socks5": 0}
        async for doc in cursor:
            proto = doc["_id"].lower()
            summary[proto] = doc["count"]
            summary["total"] += doc["count"]
        return summary

    async def acquire_proxies(self, user_doc: Dict[str, Any], protocol: str = "all", quality: str = "fast", 
                              count: int = 20, customization_plans: Optional[Dict[str, Any]] = None) -> Tuple[List[str], str]:
        
        user_id = user_doc["telegram_id"]
        plan = get_plan(user_doc.get("plan", "free"))
        
        if count > plan.max_batch_size: count = plan.max_batch_size
        if protocol == "socks5" and not plan.allow_socks5: return [], "socks5_not_allowed"
        if quality == "elite" and not plan.allow_elite_only: return [], "elite_not_allowed"

        quota_status = self.profile.get_quota_status(user_doc, customization_plans)
        if quota_status["remaining"] < count: return [], "quota_exceeded"

        zset_key = f"pool:proxies:scored"
        # Si es fast, la puntuación es la latencia max. Si no, leemos todo (100000ms max score)
        max_score = plan.max_latency_ms if quality == "fast" else 100000
        
        raw_candidates = await self.redis.zrangebyscore(zset_key, min=0, max=max_score)
        if not raw_candidates: return [], "no_proxies_available"

        acquired_proxies = []
        for raw_cand in raw_candidates:
            if len(acquired_proxies) >= count: break
            proxy_str = raw_cand.decode('utf-8')
            
            if protocol != "all":
                # Assuming standard format: protocol://ip:port or similar saved in redis
                if not proxy_str.lower().startswith(f"{protocol}://") and not proxy_str.lower().startswith(protocol):
                    continue

            lease_key = f"lease:proxy:{proxy_str}"
            is_leased = await self.redis.eval(self._acquire_lua, 1, lease_key, str(user_id), plan.lease_seconds)
            
            if is_leased == 1:
                acquired_proxies.append(proxy_str)

        if not acquired_proxies:
            return [], "no_proxies_met_criteria"

        consumed = await self.profile.consume_quota(user_id, len(acquired_proxies), user_doc, customization_plans)
        if not consumed:
            # Rollback
            if acquired_proxies:
                keys_to_del = [f"lease:proxy:{p}" for p in acquired_proxies]
                await self.redis.delete(*keys_to_del)
            return [], "quota_consumption_failed"

        filters = {"protocol": protocol, "quality": quality, "latency_max": plan.max_latency_ms}
        await self.profile.record_delivery(user_id, acquired_proxies, filters)

        return acquired_proxies, "success"
