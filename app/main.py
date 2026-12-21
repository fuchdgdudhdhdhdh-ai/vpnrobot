import asyncio,hmac,hashlib,json
from urllib.parse import parse_qsl
from types import SimpleNamespace
from contextlib import asynccontextmanager,suppress
from pathlib import Path
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .config import BOT_TOKEN,PUBLIC_BASE_URL,COURSES
from .db import init_db,log_webhook,save_user,create_order,get_course_purchases
from .bot import run_polling,bot as telegram_bot,payment_kb

BASE=Path(__file__).parent
def telegram_user(init_data:str):
    if not BOT_TOKEN: raise HTTPException(503,"Bot is not configured")
    values=dict(parse_qsl(init_data,keep_blank_values=True))
    supplied=values.pop("hash",None)
    if not supplied: raise HTTPException(401,"Missing Telegram signature")
    check="\n".join(f"{k}={v}" for k,v in sorted(values.items()))
    secret=hmac.new(b"WebAppData",BOT_TOKEN.encode(),hashlib.sha256).digest()
    expected=hmac.new(secret,check.encode(),hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected,supplied): raise HTTPException(401,"Invalid Telegram signature")
    try: return json.loads(values["user"])
    except Exception: raise HTTPException(401,"Invalid Telegram user")
@asynccontextmanager
async def lifespan(app:FastAPI):
    init_db(); task=None
    if BOT_TOKEN: task=asyncio.create_task(run_polling())
    yield
    if task:
        task.cancel()
        with suppress(asyncio.CancelledError): await task
app=FastAPI(title="P2P COURSE STORE",lifespan=lifespan)
app.mount("/static",StaticFiles(directory=BASE/"static"),name="static")
@app.get("/")
async def index(): return FileResponse(BASE/"static"/"index.html")
@app.get("/health")
async def health(): return {"ok":True,"bot_configured":bool(BOT_TOKEN)}
@app.post("/api/action")
async def miniapp_action(request:Request):
    payload=await request.json()
    user=telegram_user(str(payload.get("initData","")))
    uid=int(user["id"])
    save_user(SimpleNamespace(id=uid,username=user.get("username"),first_name=user.get("first_name","Telegram user")))
    action=payload.get("action")
    if not telegram_bot: raise HTTPException(503,"Bot is not running")
    if action=="buy":
        course_key=payload.get("course") or payload.get("plan")
        if course_key not in COURSES: raise HTTPException(400,"Unknown course")
        course=COURSES[course_key]
        oid=create_order(uid,"course",course_key,course["rub"],"RUB","telegram_stars")
        await telegram_bot.send_message(uid,f"🎓 <b>{course['title']}</b> — ровно {course['rub']:,} ₽\n\nВыбери способ оплаты курса:".replace(",", " "),reply_markup=payment_kb(oid),parse_mode="HTML")
        return {"ok":True,"message":"Заказ курса отправлен в чат с ботом"}
    if action=="tip":
        mode=payload.get("mode")
        if mode in ("daily","monthly"):
            raise HTTPException(409,"Ежедневные и ежемесячные чаевые временно недоступны: ведутся технические работы над платёжной системой в RUB.")
        amount=payload.get("amount")
        if mode!="once" or isinstance(amount,bool) or not isinstance(amount,(int,float)) or not 1<=amount<=100000:
            raise HTTPException(400,"Укажи сумму разовых чаевых от 1 до 100 000 RUB")
        oid=create_order(uid,"tip","once",float(amount),"RUB","pending")
        await telegram_bot.send_message(uid,f"💜 Разовые чаевые: {amount:g} ₽. Это отдельный платёж, не покупка курса. Выбери способ:",reply_markup=payment_kb(oid,True))
        return {"ok":True,"message":"Выбор оплаты чаевых отправлен в чат с ботом"}
    if action in ("my_courses","my_subs"):
        rows=get_course_purchases(uid)
        text="Пока нет оплаченных курсов." if not rows else "📚 <b>Мои покупки</b>\n\n"+"\n\n".join(f"🎓 <b>{r['course_title']}</b>\nПокупка: {r['created_at']}\nМатериалы: ожидают отправки администратором" for r in rows)
        await telegram_bot.send_message(uid,text,parse_mode="HTML")
        return {"ok":True,"message":"Список покупок отправлен в чат с ботом"}
    raise HTTPException(400,"Unknown action")
@app.get("/tonconnect-manifest.json")
async def ton_manifest():
    base=PUBLIC_BASE_URL or "https://example.onrender.com"
    return {"url":base,"name":"P2P COURSE STORE","iconUrl":base+"/static/icon.svg"}
@app.post("/webhooks/cryptopay")
async def cryptopay_webhook(request:Request):
    log_webhook("cryptopay_unverified",(await request.body()).decode("utf-8","replace"))
    return {"ok":True,"stored":"manual verification required"}
@app.post("/webhooks/xrocket")
async def xrocket_webhook(request:Request):
    log_webhook("xrocket_unverified",(await request.body()).decode("utf-8","replace"))
    return {"ok":True,"stored":"manual verification required"}
