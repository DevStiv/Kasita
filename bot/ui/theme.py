import html
from typing import Optional

def esc(text: Optional[str]) -> str:
    if text is None: return ""
    return html.escape(str(text))

def progress_bar(used: int, total: int, width: int = 20) -> str:
    if total <= 0: return "░" * width
    percentage = min(max(used / total, 0.0), 1.0)
    filled_blocks = int(round(percentage * width))
    empty_blocks = width - filled_blocks
    return ("▓" * filled_blocks) + ("░" * empty_blocks)

def latency_badge(ms: int) -> str:
    if ms < 500: return "🟢"
    elif ms <= 1500: return "🟡"
    return "🔴"
