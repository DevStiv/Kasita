import time
import asyncio
import aiohttp
from typing import Tuple

try:
    from aiohttp_socks import ProxyConnector
    HAS_SOCKS = True
except ImportError:
    HAS_SOCKS = False

class ProxyCheckerService:
    async def check_proxy(self, proxy_url: str, timeout: float = 6.0) -> Tuple[bool, int]:
        connector = None
        req_kwargs = {"timeout": timeout}
        
        is_socks = proxy_url.startswith("socks")
        
        if is_socks:
            if HAS_SOCKS:
                try:
                    connector = ProxyConnector.from_url(proxy_url)
                except Exception:
                    return False, 0
            else:
                # Si no hay libreria socks, fallará
                return False, 0
        else:
            req_kwargs["proxy"] = proxy_url

        try:
            async with aiohttp.ClientSession(connector=connector) as session:
                start = time.time()
                async with session.get("http://httpbin.org/ip", **req_kwargs) as resp:
                    if resp.status == 200:
                        return True, int((time.time() - start) * 1000)
        except Exception:
            pass
        return False, 0
