import asyncio,json,secrets
from aiogram import Bot,Dispatcher,F
from aiogram.filters import CommandStart,Command
from aiogram.types import Message,CallbackQuery,InlineKeyboardMarkup,InlineKeyboardButton,WebAppInfo
from .config import BOT_TOKEN,ADMIN_IDS,PUBLIC_BASE_URL,PLANS,RUB_DEMO
from .db import save_user,create_order,get_order,set_invoice,set_status,create_subscription,get_subscriptions,recent_orders,recent_users,statistics
from .payments import create_cryptopay_invoice,create_xrocket_invoice,PaymentError

bot=Bot(BOT_TOKEN) if BOT_TOKEN else None
dp=Dispatcher()
tip_modes={}
def kb(rows): return InlineKeyboardMarkup(inline_keyboard=rows)
def home_kb():
    rows=[]
    if PUBLIC_BASE_URL: rows.append([InlineKeyboardButton(text="🛍 Купить подписку",web_app=WebAppInfo(url=PUBLIC_BASE_URL))])
    rows += [[InlineKeyboardButton(text="💜 Чаевые разработчику",callback_data="tips")],[InlineKeyboardButton(text="👤 Мои подписки",callback_data="my_subs")]]
    return kb(rows)

@dp.message(CommandStart())
async def start(m:Message):
    save_user(m.from_user)
    await m.answer("✦ <b>VPN STORE</b>\n\nТвой интернет. Твои правила.\nВыбери действие:",reply_markup=home_kb(),parse_mode="HTML")

@dp.message(F.web_app_data)
async def miniapp_order(m:Message):
    try:
        data=json.loads(m.web_app_data.data); plan=data.get("plan")
        if data.get("action")!="buy" or plan not in PLANS: raise ValueError
    except Exception: return await m.answer("Не удалось прочитать заказ. Открой Mini App заново.")
    save_user(m.from_user); item=PLANS[plan]
    oid=create_order(m.from_user.id,"subscription",plan,item["rub"],"RUB","pending")
    await m.answer(f"🛍 <b>{item['title']}</b> — {item['rub']} ₽\nВыбери способ оплаты:",reply_markup=kb([
        [InlineKeyboardButton(text="🇷🇺 RUB (демо)",callback_data=f"rub:{oid}")],
        [InlineKeyboardButton(text="💎 TON / крипта через @send",callback_data=f"cryptopay:{oid}")],
        [InlineKeyboardButton(text="🚀 xRocket (TON)",callback_data=f"xrocket:{oid}:TON")],
        [InlineKeyboardButton(text="🚀 xRocket (USDT)",callback_data=f"xrocket:{oid}:USDT")]]),parse_mode="HTML")

@dp.callback_query(F.data=="tips")
async def tips(c:CallbackQuery):
    await c.message.answer("💜 <b>Чаевые разработчику</b>\nВыбери формат:",reply_markup=kb([
        [InlineKeyboardButton(text="☀️ Ежедневная подписка",callback_data="tip:daily")],
        [InlineKeyboardButton(text="🌙 Ежемесячная подписка",callback_data="tip:monthly")],
        [InlineKeyboardButton(text="💎 Одноразовая",callback_data="tip:once")]]),parse_mode="HTML")
    await c.answer()

@dp.callback_query(F.data.startswith("tip:"))
async def tip_kind(c:CallbackQuery):
    mode=c.data.split(":",1)[1]; tip_modes[c.from_user.id]=mode
    await c.message.answer("Введи сумму чаевых в рублях (от 1 до 100 000). Для одноразовой поддержки доступны криптосчета. Ежедневный/ежемесячный режим пока создаёт разовый счёт — автосписаний нет.")
    await c.answer()

@dp.message(F.text.regexp(r"^\d+(?:[.,]\d{1,2})?$"))
async def tip_amount(m:Message):
    mode=tip_modes.pop(m.from_user.id,None)
    if not mode: return
    amount=float(m.text.replace(",","."))
    if not 1<=amount<=100000: return await m.answer("Сумма должна быть от 1 до 100 000 ₽.")
    oid=create_order(m.from_user.id,"tip",mode,amount,"RUB","pending")
    rows=[[InlineKeyboardButton(text="🇷🇺 RUB (демо)",callback_data=f"rub:{oid}")],[InlineKeyboardButton(text="💎 TON / крипта через @send",callback_data=f"cryptopay:{oid}")]]
    if mode=="once": rows.append([InlineKeyboardButton(text="🚀 xRocket (TON)",callback_data=f"xrocket:{oid}:TON")])
    await m.answer(f"Сумма: {amount:g} ₽. Выбери оплату:",reply_markup=kb(rows))

@dp.callback_query(F.data.startswith("rub:"))
async def rub(c:CallbackQuery):
    oid=int(c.data.split(":")[1]); order=get_order(oid)
    if not order or order["user_id"]!=c.from_user.id: return await c.answer("Заказ не найден",show_alert=True)
    await c.message.answer(f"🧪 Заказ #{oid}: RUB — демонстрационный режим. Деньги не списаны, доступ не активирован." if RUB_DEMO else "RUB-провайдер не подключён.")
    await c.answer()

@dp.callback_query(F.data.startswith("cryptopay:"))
async def cryptopay(c:CallbackQuery):
    oid=int(c.data.split(":")[1]); order=get_order(oid)
    if not order or order["user_id"]!=c.from_user.id: return await c.answer("Заказ не найден",show_alert=True)
    try:
        iid,url=await create_cryptopay_invoice(oid,order["amount"],f"VPN STORE order #{oid}")
        set_invoice(oid,iid,url)
        await c.message.answer(f'💎 Счёт создан в Crypto Pay.\n<a href="{url}">Перейти к оплате</a>',parse_mode="HTML")
    except Exception as e: await c.message.answer(f"Не удалось создать счёт: {e}")
    await c.answer()

@dp.callback_query(F.data.startswith("xrocket:"))
async def xrocket(c:CallbackQuery):
    _,oid,currency=c.data.split(":"); oid=int(oid); order=get_order(oid)
    if not order or order["user_id"]!=c.from_user.id: return await c.answer("Заказ не найден",show_alert=True)
    try:
        iid,url=await create_xrocket_invoice(oid,order["amount"],currency,f"VPN STORE order #{oid}")
        set_invoice(oid,iid,url)
        await c.message.answer(f'🚀 Счёт xRocket ({currency}) создан.\n<a href="{url}">Перейти к оплате</a>',parse_mode="HTML")
    except Exception as e: await c.message.answer(f"Не удалось создать счёт xRocket: {e}")
    await c.answer()

@dp.callback_query(F.data=="my_subs")
async def my_subs(c:CallbackQuery):
    rows=get_subscriptions(c.from_user.id)
    text="Пока нет подписок." if not rows else "📡 <b>Мои подписки</b>\n"+"\n".join(f"{r['plan']} — до {r['expires_at']}\n<code>{r['access_key']}</code>" for r in rows)
    await c.message.answer(text,parse_mode="HTML"); await c.answer()

@dp.message(Command("admin"))
async def admin(m:Message):
    if m.from_user.id not in ADMIN_IDS: return await m.answer("⛔ Нет доступа.")
    await m.answer("🛠 <b>Админ-панель</b>",reply_markup=kb([
        [InlineKeyboardButton(text="📊 Статистика",callback_data="adm:stats")],
        [InlineKeyboardButton(text="📦 Заказы",callback_data="adm:orders")],
        [InlineKeyboardButton(text="👥 Пользователи",callback_data="adm:users")]]),parse_mode="HTML")

@dp.callback_query(F.data.startswith("adm:"))
async def admin_actions(c:CallbackQuery):
    if c.from_user.id not in ADMIN_IDS: return await c.answer("Нет доступа",show_alert=True)
    action=c.data.split(":")[1]
    if action=="stats":
        u,o,p,r=statistics(); await c.message.answer(f"Пользователи: {u}\nЗаказы: {o}\nОплачено: {p}\nСумма подтверждённых заказов: {r:g} (номинал)")
    elif action=="users":
        rows=recent_users(); await c.message.answer("Пользователи:\n"+"\n".join(f"{x['user_id']} @{x['username'] or '—'}" for x in rows) or "Пока пусто.")
    elif action=="orders":
        for x in recent_orders():
            buttons=[] if x["status"]=="paid" else [[InlineKeyboardButton(text="✅ Подтвердить вручную",callback_data=f"paid:{x['id']}")]]
            await c.message.answer(f"#{x['id']} · {x['user_id']} · {x['kind']}:{x['item']} · {x['amount']} {x['currency']} · {x['provider']} · {x['status']}",reply_markup=kb(buttons) if buttons else None)
    await c.answer()

@dp.callback_query(F.data.startswith("paid:"))
async def manual_paid(c:CallbackQuery):
    if c.from_user.id not in ADMIN_IDS: return await c.answer("Нет доступа",show_alert=True)
    oid=int(c.data.split(":")[1]); order=get_order(oid)
    if not order: return await c.answer("Заказ не найден",show_alert=True)
    set_status(oid,"paid")
    if order["kind"]=="subscription":
        plan=PLANS[order["item"]]; key="DEMO-"+secrets.token_urlsafe(16)
        create_subscription(order["user_id"],plan["title"],plan["days"],key)
        await bot.send_message(order["user_id"],f"✅ Заказ подтверждён администратором.\nДемо-ключ: <code>{key}</code>\nПодключи VPN provisioning API для настоящего доступа.",parse_mode="HTML")
    else: await bot.send_message(order["user_id"],"💜 Спасибо за поддержку!")
    await c.message.answer(f"Заказ #{oid} отмечен оплаченным. Выдан только DEMO-ключ."); await c.answer()

async def run_polling():
    if bot:
        await bot.delete_webhook(drop_pending_updates=False)
        await dp.start_polling(bot,handle_signals=False)
