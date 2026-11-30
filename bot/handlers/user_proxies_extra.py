from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from bot.ui.all_keyboards import cancel_kb
from bot.ui.menus_text import CHECK_START, DORKS_START
from sources.universal_parser import parse_proxies_universal

router = Router()

class ProxyExtraStates(StatesGroup):
    waiting_for_proxies = State()
    waiting_for_dork_keyword = State()

@router.callback_query(F.data == "u:check")
async def start_check(call: CallbackQuery, state: FSMContext):
    await call.message.edit_text(CHECK_START, reply_markup=cancel_kb(), parse_mode="HTML")
    await state.set_state(ProxyExtraStates.waiting_for_proxies)

@router.message(ProxyExtraStates.waiting_for_proxies, F.text)
async def process_check_text(message: Message, state: FSMContext, proxy_checker):
    await state.clear()
    msg = await message.answer("⏳ Parseando y comprobando proxies...")
    parsed = parse_proxies_universal(message.text)
    if not parsed: return await msg.edit_text("❌ No se encontraron proxies válidos.", reply_markup=cancel_kb())
    
    results = []
    # Test only top 5 for demo to not block too long
    for p in parsed[:5]:
        is_alive, ms = await proxy_checker.check_proxy(p.url, timeout=3.0)
        status = f"✅ Vivo ({ms}ms)" if is_alive else "🔴 Muerto"
        results.append(f"{p.formatted} -> {status}")
        
    final_text = "<b>Resultados:</b>\n" + "\n".join(results)
    if len(parsed) > 5: final_text += f"\n\n<i>(Solo se probaron 5 de {len(parsed)} por límite de demo)</i>"
    await msg.edit_text(final_text, parse_mode="HTML", reply_markup=cancel_kb())

@router.callback_query(F.data == "u:dorks")
async def start_dorks(call: CallbackQuery, state: FSMContext):
    await call.message.edit_text(DORKS_START, reply_markup=cancel_kb(), parse_mode="HTML")
    await state.set_state(ProxyExtraStates.waiting_for_dork_keyword)

@router.message(ProxyExtraStates.waiting_for_dork_keyword, F.text)
async def process_dorks(message: Message, state: FSMContext):
    await state.clear()
    kw = message.text.strip()
    dorks = [f'inurl:"{kw}" php?id=', f'ext:sql intext:"{kw}"', f'intitle:"index of" "{kw}"']
    res = "<b>🕷 Tus Dorks:</b>\n\n<code>" + "\n".join(dorks) + "</code>"
    await message.answer(res, parse_mode="HTML", reply_markup=cancel_kb())
