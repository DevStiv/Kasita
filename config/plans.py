from dataclasses import dataclass

@dataclass
class PlanConfig:
    name: str
    badge: str
    price_30d: float
    daily_quota: int
    max_batch_size: int
    lease_seconds: int
    max_latency_ms: int
    allow_socks5: bool
    allow_elite_only: bool
    max_check_items: int
    allow_advanced_check: bool
    max_dorks: int
    max_media_height: int
    cooldown_seconds: int

PLANS = {
    "free": PlanConfig(
        name="free", badge="🆓 Free", price_30d=0.0, daily_quota=50, max_batch_size=10,
        lease_seconds=300, max_latency_ms=3000, allow_socks5=False, allow_elite_only=False,
        max_check_items=20, allow_advanced_check=False, max_dorks=5, max_media_height=720, cooldown_seconds=60
    ),
    "pro": PlanConfig(
        name="pro", badge="⚡ Pro", price_30d=9.99, daily_quota=2000, max_batch_size=100,
        lease_seconds=900, max_latency_ms=1500, allow_socks5=True, allow_elite_only=True,
        max_check_items=100, allow_advanced_check=True, max_dorks=25, max_media_height=1080, cooldown_seconds=10
    ),
    "enterprise": PlanConfig(
        name="enterprise", badge="💎 Enterprise", price_30d=24.99, daily_quota=10000, max_batch_size=500,
        lease_seconds=3600, max_latency_ms=500, allow_socks5=True, allow_elite_only=True,
        max_check_items=500, allow_advanced_check=True, max_dorks=100, max_media_height=4320, cooldown_seconds=0
    )
}

def get_plan(name: str) -> PlanConfig:
    return PLANS.get(name, PLANS["free"])
