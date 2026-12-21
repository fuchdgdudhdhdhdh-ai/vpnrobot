import json
from aiogram import Bot,Dispatcher,F
from aiogram.filters import CommandStart,Command
from aiogram.types import Message,CallbackQuery,InlineKeyboardMarkup,InlineKeyboardButton,WebAppInfo,LabeledPrice
from .config import BOT_TOKEN,ADMIN_IDS,PUBLIC_BASE_URL,COURSES,COURSE_STARS
from .db import save_user,create_order,get_order,set_invoice,set_status,create_course_purchase,get_course_purchases,set_course_delivery_status,recent_orders,recent_users,statistics
from .payments import create_cryptopay_invoice,create_xrocket_invoice

bot=Bot(BOT_TOKEN) if BOT_TOKEN else None
dp=Dispatcher()
tip_modes={}
def kb(rows): return InlineKeyboardMarkup(inline_keyboard=rows)
def home_kb():
    rows=[]
    if PUBLIC_BASE_URL:
        rows.append([InlineKeyboardButton(text="🎓 Выбрать P2P-курс (Mini App)",web_app=WebAppInfo(url=PUBLIC_BASE_URL))])
    rows += [
        [InlineKeyboardButton(text="🎓 Купить курс",callback_data="buy_menu")],
        [InlineKeyboardButton(text="💜 Чаевые разработчику",callback_data="tips")],
        [InlineKeyboardButton(text="📚 Мои покупки",callback_data="my_courses")]
    ]
    return kb(rows)
def courses_kb():
    return kb([[InlineKeyboardButton(text=f"{v['title']} — {v['rub']:,} ₽".replace(",", " "),callback_data=f"course:{k}")] for k,v in COURSES.items()]+[[InlineKeyboardButton(text="⬅️ Главное меню",callback_data="home")]])
def payment_kb(oid,tip=False):
    if not tip:
        return kb([
            [InlineKeyboardButton(text="⭐ Оплатить в Telegram Stars",callback_data=f"stars:{oid}")],
            [InlineKeyboardButton(text="🇷🇺 Оплата в RUB — скоро",callback_data=f"rub:{oid}")]
        ])
    return kb([
        [InlineKeyboardButton(text="🇷🇺 Оплата в RUB",callback_data=f"tiprub:{oid}")],
        [InlineKeyboardButton(text="💎 Crypto Pay",callback_data=f"cryptopay:{oid}")],
        [InlineKeyboardButton(text="🚀 xRocket (TON)",callback_data=f"xrocket:{oid}:TON")],
        [InlineKeyboardButton(text="🚀 xRocket (USDT)",callback_data=f"xrocket:{oid}:USDT")]
    ])
async def replace_message(c,text,reply_markup=None,parse_mode=None):
    old=c.message
    await old.answer(text,reply_markup=reply_markup,parse_mode=parse_mode)
    try: await old.delete()
    except Exception: pass
def tips_kb():
    return kb([
        [InlineKeyboardButton(text="☀️ Ежедневная поддержка",callback_data="tip:daily")],
        [InlineKeyboardButton(text="🌙 Ежемесячная поддержка",callback_data="tip:monthly")],
        [InlineKeyboardButton(text="💎 Разовые чаевые",callback_data="tip:once")],
        [InlineKeyboardButton(text="⬅️ Главное меню",callback_data="home")]
    ])
async def send_course_payment(target,user_id,course_key):
    course=COURSES[course_key]
    oid=create_order(user_id,"course",course_key,course["rub"],"RUB","telegram_stars")
    amount=f"{course['rub']:,}".replace(",", " ")
    await target.answer(f"🎓 <b>{course['title']}</b> — ровно {amount} ₽\n\nОплата цифрового курса в Telegram проводится через Stars. Выбери оплату:",reply_markup=payment_kb(oid),parse_mode="HTML")
def courses_text(user_id):
    rows=get_course_purchases(user_id)
    if not rows: return "Пока нет оплаченных курсов."
    return "📚 <b>Мои покупки</b>\n\n"+"\n\n".join(f"🎓 <b>{r['course_title']}</b>\nПокупка: {r['created_at']}\nСтатус материалов: {'ожидают отправки администратором' if r['delivery_status']=='awaiting_delivery' else r['delivery_status']}" for r in rows)
async def complete_course(order_id,order):
    course=COURSES[order["item"]]
    create_course_purchase(order_id,order["user_id"],order["item"],course["title"])
    await bot.send_message(order["user_id"],f"✅ Оплата курса «{course['title']}» подтверждена!\n\nПокупка записана. Материалы и инструкции по доступу будут отправлены администратором отдельным сообщением.")
    for admin_id in ADMIN_IDS:
        await bot.send_message(admin_id,f"🎓 Новая оплаченная покупка: {course['title']}\nПользователь: {order['user_id']}\nЗаказ: #{order_id}\nОтправь покупателю материалы курса, затем отметь отправку.",reply_markup=kb([[InlineKeyboardButton(text="📨 Материалы отправлены",callback_data=f"course_delivered:{order_id}")]]))

@dp.message(CommandStart())
async def start(m:Message):
    save_user(m.from_user)
    await m.answer("✦ <b>P2P COURSE STORE</b>\n\nОбучающие курсы по P2P. Выбери подходящий формат:",reply_markup=home_kb(),parse_mode="HTML")
@dp.message(Command("buy","courses"))
async def buy_command(m:Message):
    await m.answer("🎓 <b>Выбери курс</b>\nЦена каждого курса фиксирована:",reply_markup=courses_kb(),parse_mode="HTML")
@dp.message(Command("tips"))
async def tips_command(m:Message):
    await m.answer("💜 Чаевые — добровольная поддержка проекта, отдельно от покупки курса. Выбери формат:",reply_markup=tips_kb())
@dp.message(Command("mycourses","mysubs"))
async def courses_command(m:Message):
    await m.answer(courses_text(m.from_user.id),parse_mode="HTML")
@dp.message(Command("paysupport"))
async def pay_support(m:Message):
    await m.answer("По вопросам оплаты курса напиши сюда номер заказа и опиши проблему. Запрос будет передан администрации.")
@dp.message(F.web_app_data)
async def miniapp_order(m:Message):
    try:
        data=json.loads(m.web_app_data.data); action=data.get("action")
        if action=="tips": return await m.answer("💜 Чаевые — отдельно от покупки курса:",reply_markup=tips_kb())
        if action in ("my_courses","my_subs"): return await m.answer(courses_text(m.from_user.id),parse_mode="HTML")
        course_key=data.get("course") or data.get("plan")
        if action!="buy" or course_key not in COURSES: raise ValueError
        save_user(m.from_user); await send_course_payment(m,m.from_user.id,course_key)
    except Exception: await m.answer("Не удалось обработать выбор курса. Открой Mini App заново или используй /buy.")
@dp.callback_query(F.data=="buy_menu")
async def buy_menu(c:CallbackQuery):
    await replace_message(c,"🎓 <b>Выбери P2P-курс</b>\nЦена фиксированная:",courses_kb(),"HTML"); await c.answer()
@dp.callback_query(F.data.startswith("course:"))
async def choose_course(c:CallbackQuery):
    course_key=c.data.split(":",1)[1]
    if course_key not in COURSES: return await c.answer("Курс не найден",show_alert=True)
    save_user(c.from_user); course=COURSES[course_key]
    oid=create_order(c.from_user.id,"course",course_key,course["rub"],"RUB","telegram_stars")
    amount=f"{course['rub']:,}".replace(",", " ")
    await replace_message(c,f"🎓 <b>{course['title']}</b> — ровно {amount} ₽\n\nОплата цифрового курса в Telegram проводится через Stars. Выбери оплату:",payment_kb(oid),"HTML")
    await c.answer()
@dp.callback_query(F.data=="home")
async def home(c:CallbackQuery):
    await replace_message(c,"✦ <b>P2P COURSE STORE</b>\n\nВыбери действие:",home_kb(),"HTML"); await c.answer()
@dp.callback_query(F.data=="tips")
async def tips(c:CallbackQuery):
    await replace_message(c,"💜 <b>Чаевые разработчику</b>\nЭто отдельная добровольная поддержка, не часть стоимости курса.",tips_kb(),"HTML"); await c.answer()
@dp.callback_query(F.data.startswith("tip:"))
async def tip_kind(c:CallbackQuery):
    mode=c.data.split(":",1)[1]
    if mode in ("daily","monthly"):
        await c.answer("Временно недоступно: ведутся технические работы над платёжной системой в RUB.",show_alert=True); return
    tip_modes[c.from_user.id]="once"
    await replace_message(c,"💜 Введи сумму разовых чаевых в рублях (от 1 до 100 000)."); await c.answer()
@dp.message(F.text.regexp(r"^\d+(?:[.,]\d{1,2})?$"))
async def tip_amount(m:Message):
    if tip_modes.pop(m.from_user.id,None)!="once": return
    amount=float(m.text.replace(",","."))
    if not 1<=amount<=100000: return await m.answer("Сумма должна быть от 1 до 100 000 ₽.")
    oid=create_order(m.from_user.id,"tip","once",amount,"RUB","pending")
    await m.answer(f"💜 Разовые чаевые: {amount:g} ₽. Это отдельный платёж, не покупка курса. Выбери способ:",reply_markup=payment_kb(oid,True))
@dp.callback_query(F.data.startswith("stars:"))
async def stars_payment(c:CallbackQuery):
    oid=int(c.data.split(":")[1]); order=get_order(oid)
    if not order or order["user_id"]!=c.from_user.id or order["kind"]!="course": return await c.answer("Заказ не найден",show_alert=True)
    if order["status"]=="paid": return await c.answer("Этот заказ уже оплачен",show_alert=True)
    stars=COURSE_STARS.get(order["item"],0)
    if stars<=0: return await c.answer("Стоимость в Telegram Stars ещё не настроена. Обратись к администратору.",show_alert=True)
    try:
        course=COURSES[order["item"]]
        await bot.send_invoice(chat_id=c.from_user.id,title=course["title"],description=f"Покупка цифрового курса P2P: {course['title']}",payload=f"course:{oid}",provider_token="",currency="XTR",prices=[LabeledPrice(label=course["title"],amount=stars)])
    except Exception as e:
        await c.answer(f"Не удалось создать счёт: {e}",show_alert=True); return
    await c.answer()
@dp.pre_checkout_query()
async def pre_checkout(query):
    try:
        kind,oid_text=query.invoice_payload.split(":",1); oid=int(oid_text); order=get_order(oid)
        expected=COURSE_STARS.get(order["item"],0) if order and order["kind"]=="course" else 0
        valid=bool(order and order["user_id"]==query.from_user.id and order["status"]=="pending" and kind=="course" and query.currency=="XTR" and query.total_amount==expected and expected>0)
    except Exception: valid=False
    if not valid: return await query.answer(ok=False,error_message="Заказ не найден или сумма счёта не совпадает. Напиши /paysupport.")
    await query.answer(ok=True)
@dp.message(F.successful_payment)
async def successful_payment(m:Message):
    payment=m.successful_payment
    try:
        kind,oid_text=payment.invoice_payload.split(":",1); oid=int(oid_text); order=get_order(oid)
        expected=COURSE_STARS.get(order["item"],0) if order and order["kind"]=="course" else 0
        if not (order and order["user_id"]==m.from_user.id and order["status"]=="pending" and kind=="course" and payment.currency=="XTR" and payment.total_amount==expected and expected>0):
            return await m.answer("Платёж получен, но заказ не удалось автоматически сопоставить. Напиши /paysupport.")
        set_status(oid,"paid")
        set_invoice(oid,payment.telegram_payment_charge_id,None)
        await complete_course(oid,order)
    except Exception:
        await m.answer("Платёж получен. Если покупка не появилась, напиши /paysupport.")
@dp.callback_query(F.data.startswith("rub:"))
async def rub(c:CallbackQuery):
    oid=int(c.data.split(":")[1]); order=get_order(oid)
    if not order or order["user_id"]!=c.from_user.id or order["kind"]!="course": return await c.answer("Заказ не найден",show_alert=True)
    await c.answer("Оплата курса в рублях уже скоро!",show_alert=True)
@dp.callback_query(F.data.startswith("tiprub:"))
async def tip_rub(c:CallbackQuery):
    oid=int(c.data.split(":")[1]); order=get_order(oid)
    if not order or order["user_id"]!=c.from_user.id or order["kind"]!="tip": return await c.answer("Платёж не найден",show_alert=True)
    await c.answer("Оплата чаевых в рублях уже скоро!",show_alert=True)
@dp.callback_query(F.data.startswith("cryptopay:"))
async def cryptopay(c:CallbackQuery):
    oid=int(c.data.split(":")[1]); order=get_order(oid)
    if not order or order["user_id"]!=c.from_user.id or order["kind"]!="tip": return await c.answer("Заказ не найден",show_alert=True)
    try:
        iid,url=await create_cryptopay_invoice(oid,order["amount"],f"Чаевые проекту #{oid}"); set_invoice(oid,iid,url)
        await replace_message(c,f'💎 Счёт создан для чаевых. Сумма: {order["amount"]:g} {order["currency"]}\n<a href="{url}">Перейти к оплате</a>',parse_mode="HTML")
    except Exception as e: await replace_message(c,f"Не удалось создать счёт: {e}")
    await c.answer()
@dp.callback_query(F.data.startswith("xrocket:"))
async def xrocket(c:CallbackQuery):
    _,oid,currency=c.data.split(":"); oid=int(oid); order=get_order(oid)
    if not order or order["user_id"]!=c.from_user.id or order["kind"]!="tip": return await c.answer("Платёж не найден",show_alert=True)
    try:
        iid,url=await create_xrocket_invoice(oid,order["amount"],currency,f"Чаевые проекту #{oid}"); set_invoice(oid,iid,url)
        await replace_message(c,f'🚀 Счёт xRocket ({currency}) создан для чаевых.\nСумма: {order["amount"]:g} {order["currency"]}\n<a href="{url}">Перейти к оплате</a>',parse_mode="HTML")
    except Exception as e: await replace_message(c,f"Не удалось создать счёт xRocket: {e}")
    await c.answer()
@dp.callback_query(F.data=="my_courses")
async def my_courses(c:CallbackQuery):
    await replace_message(c,courses_text(c.from_user.id),parse_mode="HTML"); await c.answer()

@dp.callback_query(F.data.startswith("course_delivered:"))
async def course_delivered(c:CallbackQuery):
    if c.from_user.id not in ADMIN_IDS: return await c.answer("Нет доступа",show_alert=True)
    oid=int(c.data.split(":")[1])
    set_course_delivery_status(oid,"delivered")
    await replace_message(c,f"По заказу #{oid} отмечено: материалы отправлены.")
    await c.answer("Статус обновлён")
\n@dp.message(Command("admin"))
async def admin(m:Message):
    if m.from_user.id not in ADMIN_IDS: return await m.answer("⛔ Нет доступа.")
    await m.answer("🛠 <b>Админ-панель</b>",reply_markup=kb([
        [InlineKeyboardButton(text="📊 Статистика",callback_data="adm:stats")],
        [InlineKeyboardButton(text="📦 Заказы",callback_data="adm:orders")],
        [InlineKeyboardButton(text="👥 Пользователи",callback_data="adm:users")]
    ]),parse_mode="HTML")
@dp.callback_query(F.data.startswith("adm:"))
async def admin_actions(c:CallbackQuery):
    if c.from_user.id not in ADMIN_IDS: return await c.answer("Нет доступа",show_alert=True)
    action=c.data.split(":")[1]
    if action=="stats":
        u,o,p,r=statistics()
        await replace_message(c,f"Пользователи: {u}\nЗаказы: {o}\nОплачено: {p}\nСумма: {r:,.0f} ₽".replace(",", " "),kb([[InlineKeyboardButton(text="⬅️ Главное меню",callback_data="home")]]))
    elif action=="users":
        users=recent_users()
        await replace_message(c,"Пользователи:\n"+"\n".join(f"{x['user_id']} @{x['username'] or '—'}" for x in users) if users else "Пользователей пока нет.")
    elif action=="orders":
        await replace_message(c,"Последние заказы:")
        for x in recent_orders():
            buttons=[] if x["status"]=="paid" or x["kind"]=="course" else [[InlineKeyboardButton(text="✅ Подтвердить вручную",callback_data=f"paid:{x['id']}")]]
            item=COURSES.get(x["item"],{}).get("title",x["item"]) if x["kind"]=="course" else "Чаевые"
            await bot.send_message(c.from_user.id,f"#{x['id']} · {x['user_id']} · {item} · {x['amount']:g} {x['currency']} · {x['status']}",reply_markup=kb(buttons) if buttons else None)
    await c.answer()
@dp.callback_query(F.data.startswith("paid:"))
async def manual_paid(c:CallbackQuery):
    if c.from_user.id not in ADMIN_IDS: return await c.answer("Нет доступа",show_alert=True)
    oid=int(c.data.split(":")[1]); order=get_order(oid)
    if not order: return await c.answer("Заказ не найден",show_alert=True)
    if order["kind"]=="course": return await c.answer("Курсы подтверждаются оплатой Telegram Stars.",show_alert=True)
    if order["status"]=="paid": return await c.answer("Заказ уже подтверждён",show_alert=True)
    set_status(oid,"paid")
    await bot.send_message(order["user_id"],f"💜 Спасибо за чаевые! Получено: {order['amount']:g} ₽.")
    await replace_message(c,f"Чаевые по заказу #{oid} подтверждены."); await c.answer()
async def run_polling():
    if bot:
        await bot.delete_webhook(drop_pending_updates=False)
        await dp.start_polling(bot,handle_signals=False)
