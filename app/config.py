import os
from dotenv import load_dotenv
load_dotenv()

BOT_TOKEN=os.getenv("BOT_TOKEN","").strip()
ADMIN_IDS={int(x) for x in os.getenv("ADMIN_IDS","").split(",") if x.strip().isdigit()}
PUBLIC_BASE_URL=os.getenv("PUBLIC_BASE_URL","").rstrip("/")
CRYPTOPAY_TOKEN=os.getenv("CRYPTOPAY_TOKEN","").strip()
XROCKET_TOKEN=os.getenv("XROCKET_TOKEN","").strip()
TON_RUB_RATE=float(os.getenv("TON_RUB_RATE","0"))
USDT_RUB_RATE=float(os.getenv("USDT_RUB_RATE","0"))
RUB_DEMO=os.getenv("RUB_DEMO","true").lower()=="true"
DATABASE_PATH=os.getenv("DATABASE_PATH","vpnrobot.sqlite3")
COURSES={"basic":{"title":"Обычный курс","rub":15000},"curator":{"title":"Курс с куратором","rub":45000},"all_inclusive":{"title":"Курс «Всё включено»","rub":70000}}

COURSE_STARS={
    "basic": int(os.getenv("COURSE_BASIC_STARS","0")),
    "curator": int(os.getenv("COURSE_CURATOR_STARS","0")),
    "all_inclusive": int(os.getenv("COURSE_ALL_INCLUSIVE_STARS","0")),
}
