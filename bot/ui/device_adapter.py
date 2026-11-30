from dataclasses import dataclass
from aiogram.types import BufferedInputFile

@dataclass
class DeliveryPlan:
    mode: str
    text_content: str = ""
    file_content: BufferedInputFile = None

class DeviceDeliveryAdapter:
    @staticmethod
    def prepare_delivery(items: list, header: str = "", max_text_len: int = 3500, filename: str = "proxies.txt") -> DeliveryPlan:
        if not items: return DeliveryPlan(mode="text", text_content=f"{header}\n\n<i>No se encontraron resultados.</i>")
        full_str = "\n".join(items)
        if len(full_str) > max_text_len or len(items) > 50:
            file_bytes = full_str.encode('utf-8')
            return DeliveryPlan(mode="document", text_content=f"{header}\n\n<i>Los resultados se envían en archivo debido a su longitud.</i>", file_content=BufferedInputFile(file_bytes, filename=filename))
        return DeliveryPlan(mode="text", text_content=f"{header}\n\n<code>{full_str}</code>")
