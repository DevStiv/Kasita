import hashlib, math, aiohttp
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional

@dataclass
class AppScanReport:
    filename: str
    size_bytes: int
    md5: str
    sha1: str
    sha256: str
    entropy: float
    magic_type: str
    suspicious_strings_found: List[str] = field(default_factory=list)
    permissions_found: List[str] = field(default_factory=list)
    virustotal_stats: Optional[Dict[str, Any]] = None

class AppSecurityScannerService:
    def __init__(self, vt_api_key: Optional[str] = None):
        self.vt_api_key = vt_api_key

    def _calculate_entropy(self, data: bytes) -> float:
        if not data: return 0.0
        entropy = 0.0
        counts = [0] * 256
        for byte in data: counts[byte] += 1
        for count in counts:
            if count > 0:
                p = count / len(data)
                entropy -= p * math.log2(p)
        return entropy

    def _identify_magic(self, data: bytes) -> str:
        if data.startswith(b'PK\x03\x04'): return "ZIP/APK Archive"
        if data.startswith(b'dex\n'): return "Dalvik Executable (DEX)"
        if data.startswith(b'\x7fELF'): return "ELF Executable"
        if data.startswith(b'MZ'): return "PE Windows Executable"
        if data.startswith(b'%PDF'): return "PDF Document"
        return "Unknown File Type"
        
    def _find_suspicious_strings(self, data: bytes) -> List[str]:
        sus_patterns = [
            b"exec(", b"eval(", b"system(", b"Runtime.getRuntime().exec",
            b"curl -", b"wget ", b"/bin/sh", b"/system/bin/sh"
        ]
        found = []
        for pattern in sus_patterns:
            if pattern in data:
                found.append(pattern.decode('utf-8', errors='ignore'))
        return list(set(found))

    def _extract_android_permissions(self, data: bytes) -> List[str]:
        permissions = set()
        idx = 0
        perm_prefix = b"android.permission."
        while True:
            idx = data.find(perm_prefix, idx)
            if idx == -1: break
            end_idx = data.find(b"\x00", idx)
            if end_idx == -1: end_idx = idx + 100
            try:
                perm = data[idx:end_idx].decode('utf-8', errors='ignore')
                perm = ''.join(c for c in perm if c.isalnum() or c in '._')
                permissions.add(perm)
            except Exception: pass
            idx += len(perm_prefix)
        return list(permissions)

    async def scan_bytes(self, filename: str, content: bytes, check_cloud_hash: bool = True) -> AppScanReport:
        sha256_hash = hashlib.sha256(content).hexdigest()
        vt_stats = None
        if check_cloud_hash and self.vt_api_key:
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(f"https://www.virustotal.com/api/v3/files/{sha256_hash}", headers={"x-apikey": self.vt_api_key}, timeout=10) as resp:
                        if resp.status == 200:
                            d = await resp.json()
                            vt_stats = d.get("data", {}).get("attributes", {}).get("last_analysis_stats", {})
            except Exception: pass
            
        return AppScanReport(
            filename=filename, size_bytes=len(content),
            md5=hashlib.md5(content).hexdigest(), sha1=hashlib.sha1(content).hexdigest(), sha256=sha256_hash,
            entropy=self._calculate_entropy(content), magic_type=self._identify_magic(content),
            suspicious_strings_found=self._find_suspicious_strings(content), 
            permissions_found=self._extract_android_permissions(content), 
            virustotal_stats=vt_stats
        )
