import asyncio
from contextlib import asynccontextmanager,suppress
from pathlib import Path
from fastapi import FastAPI,Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .config import BOT_TOKEN,PUBLIC_BASE_URL
from .db import init_db,log_webhook
from .bot import run_polling

BASE=Path(__file__).parent
@asynccontextmanager
async def lifespan(app:FastAPI):
    init_db(); task=None
    if BOT_TOKEN: task=asyncio.create_task(run_polling())
    yield
    if task:
        task.cancel()
        with suppress(asyncio.CancelledError): await task

app=FastAPI(title="VPN STORE",lifespan=lifespan)
app.mount("/static",StaticFiles(directory=BASE/"static"),name="static")
@app.get("/")
async def index(): return FileResponse(BASE/"static"/"index.html")
@app.get("/health")
async def health(): return {"ok":True,"bot_configured":bool(BOT_TOKEN)}
@app.get("/tonconnect-manifest.json")
async def ton_manifest():
    base=PUBLIC_BASE_URL or "https://example.onrender.com"
    return {"url":base,"name":"VPN STORE","iconUrl":base+"/static/icon.svg"}
@app.post("/webhooks/cryptopay")
async def cryptopay_webhook(request:Request):
    log_webhook("cryptopay_unverified",(await request.body()).decode("utf-8","replace"))
    return {"ok":True,"stored":"manual verification required"}
@app.post("/webhooks/xrocket")
async def xrocket_webhook(request:Request):
    log_webhook("xrocket_unverified",(await request.body()).decode("utf-8","replace"))
    return {"ok":True,"stored":"manual verification required"}
