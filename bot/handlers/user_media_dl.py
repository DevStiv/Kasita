import shutil
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from bot.ui.menus_text import MEDIA_DL_START
from bot.ui.all_keyboards import cancel_kb
from services.media_downloader_service import create_temp_media_dir

router = Router()
class MediaStates(StatesGroup):
    waiting_for_url = State(); mode = State()

@router.callback_query(F.data == "u:media")
async def start_media(call: CallbackQuery, state: FSMContext, settings):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎵 Audio (MP3)", callback_data="u:dl_mode:audio"), InlineKeyboardButton(text="🎥 Video (MP4)", callback_data="u:dl_mode:video")],
        [InlineKeyboardButton(text="❌ Cancelar", callback_data="u:home")]
    ])
    await call.message.edit_text(MEDIA_DL_START.format(max_mb=settings.MAX_MEDIA_FILE_MB, max_sec=settings.MAX_MEDIA_DURATION_SEC), reply_markup=kb, parse_mode="HTML")

@router.callback_query(F.data.startswith("u:dl_mode:"))
async def select_media_mode(call: CallbackQuery, state: FSMContext):
    await state.update_data(mode=call.data.split(":")[-1])
    await state.set_state(MediaStates.waiting_for_url)
    await call.message.edit_text("Envía ahora el enlace de YouTube, TikTok, X, etc.", reply_markup=cancel_kb())

@router.message(MediaStates.waiting_for_url, F.text)
async def process_media_url(message: Message, state: FSMContext, media_downloader, user_doc):
    mode = (await state.get_data()).get("mode", "video")
    await state.clear()
    msg = await message.answer("⏳ Descargando...")
    work_dir = create_temp_media_dir()
    
    try:
        from config.plans import get_plan
        plan = get_plan(user_doc.get("plan", "free"))
        result = await media_downloader.download_media(message.text.strip(), mode, work_dir, max_height=plan.max_media_height)
        
        if not result.success: return await msg.edit_text(f"❌ Error:\n<code>{result.error_msg}</code>", parse_mode="HTML", reply_markup=cancel_kb())
            
        await msg.edit_text("✅ Subiendo a Telegram...")
        if mode == "audio": await message.answer_audio(FSInputFile(result.filepath), caption=f"🎵 {result.title}")
        else: await message.answer_video(FSInputFile(result.filepath), caption=f"🎥 {result.title}")
        await msg.delete()
    finally: shutil.rmtree(work_dir, ignore_errors=True)
