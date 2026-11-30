import asyncio
import logging
import certifi
import motor.motor_asyncio
import redis.asyncio as redis
from aiogram import Bot, Dispatcher

from config.settings import Settings
from security.crypto import SaaSCryptoService

from services.user_profile_service import UserProfileService
from services.pool_service import PoolService
from services.billing_payments import BillingPaymentService
from services.margin_analytics_service import MarginAnalyticsService
from services.customization_service import CustomizationService
from services.app_scanner_service import AppSecurityScannerService
from services.media_downloader_service import UniversalMediaDownloaderService
from services.user_inspector_service import UserInspectorService
from services.proxy_checker_service import ProxyCheckerService

from bot.middlewares.auth_quota import AuthQuotaMiddleware
from bot.handlers import (
    user,
    user_app_scan,
    user_media_dl,
    user_proxies_extra,
    admin_userinfo,
    owner_tools,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def main():
    logger.info("Iniciando ANON OSINT NEXUS (Proxy & Security SaaS)...")
    settings = Settings.from_env()

    mongo_client = motor.motor_asyncio.AsyncIOMotorClient(
        settings.MONGO_URI,
        tlsCAFile=certifi.where(),
        serverSelectionTimeoutMS=20000,
    )
    mongo_db = mongo_client[settings.MONGO_DB_NAME]
    redis_client = redis.from_url(settings.REDIS_URL)
    crypto = SaaSCryptoService(master_key=settings.ENCRYPTION_MASTER_KEY)

    profile_service = UserProfileService(
        mongo_db,
        redis_client,
        crypto,
        settings.DEFAULT_LANGUAGE,
        settings.DEFAULT_TIMEZONE,
    )
    pool_service = PoolService(mongo_db, redis_client, crypto, profile_service)
    billing_service = BillingPaymentService(
        mongo_db, crypto, profile_service, settings.PAYMENTS_CURRENCY
    )
    margin_service = MarginAnalyticsService(mongo_db)
    customization_service = CustomizationService(mongo_db, redis_client)
    app_scanner = AppSecurityScannerService(vt_api_key=settings.VIRUSTOTAL_API_KEY)
    media_downloader = UniversalMediaDownloaderService(
        max_file_mb=settings.MAX_MEDIA_FILE_MB,
        max_duration_sec=settings.MAX_MEDIA_DURATION_SEC,
    )
    inspector_service = UserInspectorService(
        mongo_db, redis_client, crypto, profile_service
    )
    proxy_checker = ProxyCheckerService()

    bot = Bot(token=settings.BOT_TOKEN)
    dp = Dispatcher(
        bot=bot,
        settings=settings,
        crypto=crypto,
        mongo_db=mongo_db,
        redis_client=redis_client,
        profile_service=profile_service,
        pool_service=pool_service,
        billing_service=billing_service,
        margin_service=margin_service,
        customization_service=customization_service,
        app_scanner=app_scanner,
        media_downloader=media_downloader,
        inspector_service=inspector_service,
        proxy_checker=proxy_checker,
    )

    dp.update.middleware(AuthQuotaMiddleware())
    dp.include_router(user.router)
    dp.include_router(user_app_scan.router)
    dp.include_router(user_media_dl.router)
    dp.include_router(user_proxies_extra.router)
    dp.include_router(admin_userinfo.router)
    dp.include_router(owner_tools.router)

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        await redis_client.close()
        mongo_client.close()


if __name__ == "__main__":
    asyncio.run(main())

