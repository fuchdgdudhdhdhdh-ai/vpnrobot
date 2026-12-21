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
PLANS={"day":{"title":"1 день","days":1,"rub":50},"week":{"title":"7 дней","days":7,"rub":100},"month":{"title":"30 дней","days":30,"rub":200}}
