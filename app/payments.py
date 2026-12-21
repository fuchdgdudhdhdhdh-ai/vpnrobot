import httpx
from .config import CRYPTOPAY_TOKEN,XROCKET_TOKEN,TON_RUB_RATE,USDT_RUB_RATE

class PaymentError(RuntimeError): pass

async def create_cryptopay_invoice(order_id:int,amount_rub:float,description:str):
    if not CRYPTOPAY_TOKEN: raise PaymentError("Не настроен CRYPTOPAY_TOKEN в Render Environment.")
    payload={"currency_type":"fiat","fiat":"RUB","amount":f"{amount_rub:.2f}","accepted_assets":"TON,USDT,BTC,ETH,LTC,BNB,TRX,USDC","description":description[:1024],"payload":str(order_id),"expires_in":3600,"allow_comments":False,"allow_anonymous":False}
    async with httpx.AsyncClient(timeout=20) as client:
        response=await client.post("https://pay.crypt.bot/api/createInvoice",json=payload,headers={"Crypto-Pay-API-Token":CRYPTOPAY_TOKEN})
    data=response.json()
    if response.is_error or not data.get("ok"): raise PaymentError(f"Crypto Pay API: {data}")
    result=data["result"]
    return str(result["invoice_id"]),result.get("bot_invoice_url") or result.get("pay_url")

async def create_xrocket_invoice(order_id:int,amount_rub:float,currency:str,description:str):
    if not XROCKET_TOKEN: raise PaymentError("Не настроен XROCKET_TOKEN в Render Environment.")
    rate={"TON":TON_RUB_RATE,"USDT":USDT_RUB_RATE}.get(currency,0)
    if rate<=0: raise PaymentError(f"Укажи {currency}_RUB_RATE в Render Environment (курс RUB за 1 {currency}).")
    amount_crypto=amount_rub/rate
    payload={"priceAmount":f"{amount_crypto:.6f}","priceCurrency":currency,"description":description[:255],"numPayments":1,"clientInvoiceId":str(order_id)}
    async with httpx.AsyncClient(timeout=20) as client:
        response=await client.post("https://pay.api.xrocket.exchange/api/v1/invoices",json=payload,headers={"Authorization":f"Bearer {XROCKET_TOKEN}","Content-Type":"application/json"})
    data=response.json()
    if response.is_error: raise PaymentError(f"xRocket API: {data}")
    result=data.get("data",data); links=result.get("links") or {}
    url=links.get("telegramBotLink") or links.get("webLink")
    invoice_id=result.get("id") or result.get("invoiceId")
    if not invoice_id or not url: raise PaymentError(f"Неожиданный ответ xRocket: {data}")
    return str(invoice_id),url
