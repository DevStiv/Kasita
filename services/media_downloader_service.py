import os, tempfile, asyncio
from dataclasses import dataclass
from typing import Optional, Dict, Any
import yt_dlp

@dataclass
class MediaDownloadResult:
    success: bool
    filepath: Optional[str] = None
    title: str = ""
    duration: int = 0
    error_msg: str = ""

def create_temp_media_dir() -> str:
    return tempfile.mkdtemp(prefix="saas_media_")

class UniversalMediaDownloaderService:
    def __init__(self, max_file_mb: float = 48.0, max_duration_sec: int = 1800):
        self.max_file_mb = max_file_mb
        self.max_duration_sec = max_duration_sec

    def _extract_info_sync(self, url: str) -> Dict[str, Any]:
        ydl_opts = {'quiet': True, 'no_warnings': True, 'extract_flat': False}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            return ydl.extract_info(url, download=False)
            
    async def probe_url(self, url: str) -> Dict[str, Any]:
        try:
            info = await asyncio.to_thread(self._extract_info_sync, url)
            duration = info.get('duration', 0) or 0
            filesize = info.get('filesize') or info.get('filesize_approx')
            if not filesize and duration > 0: filesize = (duration * 128 * 1024) / 8
            return {"valid": True, "title": info.get('title', 'Unknown'), "duration": duration, "filesize_bytes": filesize or 0}
        except Exception as e:
            return {"valid": False, "error": str(e)}

    def _download_sync(self, url: str, mode: str, work_dir: str, max_height: int) -> MediaDownloadResult:
        outtmpl = os.path.join(work_dir, '%(title)s.%(ext)s')
        ydl_opts = {
            'outtmpl': outtmpl, 'quiet': True, 'no_warnings': True,
            'max_filesize': int(self.max_file_mb * 1024 * 1024), 'noplaylist': True,
        }
        if mode == "audio":
            ydl_opts['format'] = 'bestaudio/best'
            ydl_opts['postprocessors'] = [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '192'}]
        else:
            ydl_opts['format'] = f'bestvideo[height<={max_height}][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best'
            ydl_opts['merge_output_format'] = 'mp4'

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                title = info.get('title', 'media')
                duration = info.get('duration', 0)
                if duration > self.max_duration_sec:
                    return MediaDownloadResult(success=False, error_msg="Video too long")
                
                ext = "mp3" if mode == "audio" else "mp4"
                dl_file = None
                for root, _, files in os.walk(work_dir):
                    for f in files:
                        if f.endswith(f".{ext}"): dl_file = os.path.join(root, f); break
                    if dl_file: break
                
                if dl_file: return MediaDownloadResult(success=True, filepath=dl_file, title=title, duration=duration)
                return MediaDownloadResult(success=False, error_msg="Downloaded file not found")
        except Exception as e: return MediaDownloadResult(success=False, error_msg=str(e))

    async def download_media(self, url: str, mode: str, work_dir: str, max_height: int = 720) -> MediaDownloadResult:
        if mode not in ["audio", "video"]: return MediaDownloadResult(success=False, error_msg="Invalid mode")
        return await asyncio.to_thread(self._download_sync, url, mode, work_dir, max_height)
