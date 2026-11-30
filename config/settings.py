import os
from dataclasses import dataclass
from typing import Set, List

@dataclass
class Settings:
    BOT_TOKEN: str
    OWNER_IDS: Set[int]
    ADMIN_IDS: Set[int]
    FORCE_JOIN_CHANNELS: List[str]
    MONGO_URI: str
    MONGO_DB_NAME: str
    REDIS_URL: str
    ENCRYPTION_MASTER_KEY: str
    LOG_CHANNEL_TERMINAL: int
    LOG_CHANNEL_USERS: int
    LOG_CHANNEL_SCRAPER: int
    LOG_CHANNEL_CHECKER: int
    
    CHECKER_CONCURRENCY: int = 150
    CHECKER_TIMEOUT_SECONDS: float = 6.0
    MAX_FAIL_STRIKES: int = 3
    FETCH_INTERVAL_SECONDS: int = 900
    DEFAULT_SCRAPE_LIMIT: int = 500
    MAX_SCRAPE_RESPONSE_MB: float = 15.0
    AUTO_CLEANER_INTERVAL_SECONDS: int = 900
    DEAD_PROXY_RETENTION_HOURS: int = 24
    DELIVERY_HISTORY_RETENTION_DAYS: int = 30
    USER_CHECK_CONCURRENCY: int = 80
    
    DEFAULT_LANGUAGE: str = "es"
    DEFAULT_TIMEZONE: str = "UTC"
    
    PAYMENTS_MANUAL_ENABLED: bool = True
    PAYMENTS_AUTO_ENABLED: bool = False
    PAYMENTS_CURRENCY: str = "USDT"
    PAYMENT_WEBHOOK_SECRET: str = ""
    
    VIRUSTOTAL_API_KEY: str = ""
    MAX_APP_SCAN_MB: float = 25.0
    MAX_MEDIA_FILE_MB: float = 48.0
    MAX_MEDIA_DURATION_SEC: int = 1800

    @classmethod
    def from_env(cls) -> "Settings":
        def parse_ids(env_val: str) -> Set[int]:
            if not env_val: return set()
            return {int(x.strip()) for x in env_val.split(",") if x.strip().isdigit()}
        
        def parse_list(env_val: str) -> List[str]:
            if not env_val: return []
            return [x.strip() for x in env_val.split(",") if x.strip()]

        return cls(
            BOT_TOKEN=os.getenv("BOT_TOKEN", ""),
            OWNER_IDS=parse_ids(os.getenv("OWNER_IDS", "")),
            ADMIN_IDS=parse_ids(os.getenv("ADMIN_IDS", "")),
            FORCE_JOIN_CHANNELS=parse_list(os.getenv("FORCE_JOIN_CHANNELS", "")),
            MONGO_URI=os.getenv("MONGO_URI", "mongodb://localhost:27017"),
            MONGO_DB_NAME=os.getenv("MONGO_DB_NAME", "proxynexus_saas"),
            REDIS_URL=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
            ENCRYPTION_MASTER_KEY=os.getenv("ENCRYPTION_MASTER_KEY", "default_master_key_must_be_changed"),
            LOG_CHANNEL_TERMINAL=int(os.getenv("LOG_CHANNEL_TERMINAL", "0")),
            LOG_CHANNEL_USERS=int(os.getenv("LOG_CHANNEL_USERS", "0")),
            LOG_CHANNEL_SCRAPER=int(os.getenv("LOG_CHANNEL_SCRAPER", "0")),
            LOG_CHANNEL_CHECKER=int(os.getenv("LOG_CHANNEL_CHECKER", "0")),
            CHECKER_CONCURRENCY=int(os.getenv("CHECKER_CONCURRENCY", "150")),
            CHECKER_TIMEOUT_SECONDS=float(os.getenv("CHECKER_TIMEOUT_SECONDS", "6.0")),
            MAX_FAIL_STRIKES=int(os.getenv("MAX_FAIL_STRIKES", "3")),
            FETCH_INTERVAL_SECONDS=int(os.getenv("FETCH_INTERVAL_SECONDS", "900")),
            DEFAULT_SCRAPE_LIMIT=int(os.getenv("DEFAULT_SCRAPE_LIMIT", "500")),
            MAX_SCRAPE_RESPONSE_MB=float(os.getenv("MAX_SCRAPE_RESPONSE_MB", "15.0")),
            AUTO_CLEANER_INTERVAL_SECONDS=int(os.getenv("AUTO_CLEANER_INTERVAL_SECONDS", "900")),
            DEAD_PROXY_RETENTION_HOURS=int(os.getenv("DEAD_PROXY_RETENTION_HOURS", "24")),
            DELIVERY_HISTORY_RETENTION_DAYS=int(os.getenv("DELIVERY_HISTORY_RETENTION_DAYS", "30")),
            USER_CHECK_CONCURRENCY=int(os.getenv("USER_CHECK_CONCURRENCY", "80")),
            DEFAULT_LANGUAGE=os.getenv("DEFAULT_LANGUAGE", "es"),
            DEFAULT_TIMEZONE=os.getenv("DEFAULT_TIMEZONE", "UTC"),
            PAYMENTS_MANUAL_ENABLED=os.getenv("PAYMENTS_MANUAL_ENABLED", "True").lower() == "true",
            PAYMENTS_AUTO_ENABLED=os.getenv("PAYMENTS_AUTO_ENABLED", "False").lower() == "true",
            PAYMENTS_CURRENCY=os.getenv("PAYMENTS_CURRENCY", "USDT"),
            PAYMENT_WEBHOOK_SECRET=os.getenv("PAYMENT_WEBHOOK_SECRET", ""),
            VIRUSTOTAL_API_KEY=os.getenv("VIRUSTOTAL_API_KEY", ""),
            MAX_APP_SCAN_MB=float(os.getenv("MAX_APP_SCAN_MB", "25.0")),
            MAX_MEDIA_FILE_MB=float(os.getenv("MAX_MEDIA_FILE_MB", "48.0")),
            MAX_MEDIA_DURATION_SEC=int(os.getenv("MAX_MEDIA_DURATION_SEC", "1800"))
        )
