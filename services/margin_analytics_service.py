from datetime import datetime, timedelta
from typing import Dict, Any, Optional

DEFAULT_COST_MODEL = {
    "monthly_fixed_cost": 50.0,
    "cost_per_1k_proxies": 0.05,
    "cost_per_media_job": 0.001,
    "cost_per_app_scan": 0.005,
    "currency": "USDT"
}

class MarginAnalyticsService:
    def __init__(self, mongo_db):
        self.db = mongo_db
        self.config_col = self.db["system_config"]
        self.orders_col = self.db["billing_orders"]
        self.deliveries_col = self.db["deliveries"]
        self.users_col = self.db["users"]
        self.tasks_col = self.db["analytics_tasks_usage"]

    async def ensure_defaults(self):
        doc = await self.config_col.find_one({"_id": "cost_model"})
        if not doc:
            model = DEFAULT_COST_MODEL.copy()
            model["_id"] = "cost_model"
            await self.config_col.insert_one(model)

    async def get_cost_model(self) -> Dict[str, Any]:
        doc = await self.config_col.find_one({"_id": "cost_model"})
        if doc:
            doc.pop("_id", None)
            return doc
        return DEFAULT_COST_MODEL.copy()

    async def update_cost_param(self, key: str, value: Any, admin_id: int) -> bool:
        await self.ensure_defaults()
        result = await self.config_col.update_one(
            {"_id": "cost_model"},
            {"$set": {key: value, "last_updated_by": admin_id, "last_updated_at": datetime.utcnow()}}
        )
        return result.modified_count > 0

    async def compute_period_report(self, days: int = 30, plans_cfg: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        start_date = datetime.utcnow() - timedelta(days=days)
        cost_model = await self.get_cost_model()

        orders_cursor = self.orders_col.aggregate([
            {"$match": {"status": "approved", "updated_at": {"$gte": start_date}}},
            {"$group": {"_id": "$mode", "total": {"$sum": "$amount"}}}
        ])
        
        income_manual = 0.0
        income_auto = 0.0
        async for doc in orders_cursor:
            if doc["_id"] == "manual": income_manual += doc["total"]
            else: income_auto += doc["total"]

        total_income = income_manual + income_auto

        fixed_monthly = float(cost_model.get("monthly_fixed_cost", 0.0))
        prorated_fixed_cost = (fixed_monthly / 30.0) * days

        deliv_cursor = self.deliveries_col.aggregate([
            {"$match": {"delivered_at": {"$gte": start_date}}},
            {"$group": {"_id": None, "total_proxies": {"$sum": "$count"}}}
        ])
        total_proxies = 0
        async for doc in deliv_cursor:
            total_proxies = doc.get("total_proxies", 0)
        
        cost_proxies = (total_proxies / 1000.0) * float(cost_model.get("cost_per_1k_proxies", 0.0))

        tasks_cursor = self.tasks_col.aggregate([
            {"$match": {"created_at": {"$gte": start_date}}},
            {"$group": {"_id": "$task_type", "count": {"$sum": 1}}}
        ])
        media_count, scan_count = 0, 0
        async for doc in tasks_cursor:
            if doc["_id"] == "media": media_count = doc["count"]
            elif doc["_id"] == "scan": scan_count = doc["count"]

        cost_media = media_count * float(cost_model.get("cost_per_media_job", 0.0))
        cost_scan = scan_count * float(cost_model.get("cost_per_app_scan", 0.0))

        total_variable_cost = cost_proxies + cost_media + cost_scan
        total_cost = prorated_fixed_cost + total_variable_cost
        
        net_profit = total_income - total_cost
        margin_pct = (net_profit / total_income * 100.0) if total_income > 0 else 0.0
        break_even = total_cost

        users_dist = {}
        users_cursor = self.users_col.aggregate([
            {"$group": {"_id": "$plan", "count": {"$sum": 1}}}
        ])
        async for doc in users_cursor:
            users_dist[doc["_id"]] = doc["count"]

        return {
            "period_days": days,
            "currency": cost_model.get("currency", "USDT"),
            "income": {"manual": round(income_manual, 4), "auto": round(income_auto, 4), "total": round(total_income, 4)},
            "costs": {
                "fixed_prorated": round(prorated_fixed_cost, 4),
                "proxies": round(cost_proxies, 4),
                "media": round(cost_media, 4),
                "scans": round(cost_scan, 4),
                "total_variable": round(total_variable_cost, 4),
                "total": round(total_cost, 4)
            },
            "profitability": {"net_profit": round(net_profit, 4), "margin_percent": round(margin_pct, 2), "break_even": round(break_even, 4)},
            "metrics": {"proxies_delivered": total_proxies, "media_jobs": media_count, "app_scans": scan_count, "users_by_plan": users_dist}
        }
