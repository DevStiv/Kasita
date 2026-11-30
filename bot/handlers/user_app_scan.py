from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from bot.ui.menus_text import APP_SCAN_START
from bot.ui.all_keyboards import cancel_kb
from bot.ui.theme import esc
import io

router = Router()
class AppScanStates(StatesGroup): waiting_for_file = State()

@router.callback_query(F.data == "u:appscan")
async def start_appscan(call: CallbackQuery, state: FSMContext, settings):
    await call.message.edit_text(APP_SCAN_START.format(max_mb=settings.MAX_APP_SCAN_MB), reply_markup=cancel_kb(), parse_mode="HTML")
    await state.set_state(AppScanStates.waiting_for_file)

@router.message(AppScanStates.waiting_for_file, F.document)
async def process_appscan_doc(message: Message, state: FSMContext, settings, app_scanner, bot):
    await state.clear()
    doc = message.document
    if doc.file_size / (1024 * 1024) > settings.MAX_APP_SCAN_MB:
        return await message.answer("❌ Archivo muy pesado.", reply_markup=cancel_kb())

    msg = await message.answer("⏳ Descargando y analizando...")
    mem = io.BytesIO()
    await bot.download_file((await bot.get_file(doc.file_id)).file_path, destination=mem)
    report = await app_scanner.scan_bytes(doc.file_name, mem.getvalue(), check_cloud_hash=True)
    
    sus = len(report.suspicious_strings_found)
    veredicto = "🟡 MEDIUM" if sus > 0 or report.entropy > 7.5 else "🟢 LOW"
    if report.virustotal_stats and report.virustotal_stats.get('malicious', 0) > 0: veredicto = "🔴 HIGH"

    out = f"<b>🦠 Reporte: {esc(report.filename)}</b>\n<b>Veredicto:</b> {veredicto}\n<b>Tipo:</b> {report.magic_type}\n<b>Entropía:</b> {report.entropy:.2f}\n<b>SHA256:</b> <code>{report.sha256}</code>\n<b>Sospechosas:</b> {sus} encontradas"
    await msg.edit_text(out, parse_mode="HTML")
