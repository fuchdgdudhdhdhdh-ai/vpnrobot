# VPN STORE — Telegram Mini App + Bot (Render)

Python 3.11 · aiogram 3 · FastAPI · SQLite · Render Web Service.

## Что реализовано
- Telegram-бот с меню, Mini App и передачей выбранного тарифа в чат.
- Тарифы: 1 день — 50 ₽, 7 дней — 100 ₽, 30 дней — 200 ₽.
- Чаевые: ежедневный, ежемесячный и разовый варианты; произвольная сумма.
- RUB demo checkout (без списания и без автоматической активации).
- Создание Crypto Pay invoice в RUB с оплатой поддерживаемыми криптоактивами (включая TON), а также xRocket invoice.
- Админ-команды /admin: статистика, последние заказы, пользователи, ручное подтверждение заказа.
- /health для Render health check.

## Развёртывание на Render
1. Открой https://dashboard.render.com/ → New → Blueprint.
2. Подключи GitHub и выбери fuchdgdudhdhdhdh-ai/vpnrobot.
3. Render прочитает render.yaml и создаст Web Service.
4. В Environment добавь BOT_TOKEN, ADMIN_IDS, PUBLIC_BASE_URL, CRYPTOPAY_TOKEN и XROCKET_TOKEN (последние два по необходимости; для xRocket также задай TON_RUB_RATE и/или USDT_RUB_RATE (курс в RUB за 1 монету)).
5. Нажми Deploy и проверь https://ИМЯ.onrender.com/health.
6. В @BotFather настрой Mini App URL на https://ИМЯ.onrender.com.
7. Отправь боту /start.

FastAPI обслуживает Mini App, а aiogram запускает polling в фоне в том же Web Service. Не запускай второй экземпляр polling параллельно.

## Production caveats
- Бесплатная файловая система Render эфемерная: SQLite может сброситься при redeploy/restart. Для постоянных заказов добавь Persistent Disk и задай DATABASE_PATH=/var/data/vpnrobot.sqlite3 либо подключи PostgreSQL.
- VPN provisioning пока заглушка: после ручного подтверждения заказа выдаётся DEMO-ключ, не рабочая VPN-конфигурация. Подключи свой VPN control plane в app/bot.py.
- Webhook endpoints только сохраняют входящие события. Они НЕ активируют заказ автоматически. Перед автоматической выдачей реализуй официальную проверку подписи webhook, сверку invoice ID, payload, суммы, валюты и статуса через API провайдера.
- Для xRocket задаются TON_RUB_RATE и USDT_RUB_RATE — курс в рублях за 1 монету. Установи актуальные значения перед включением оплаты, обновляй курс вручную; без курса создание счёта блокируется.
- Ежедневные и ежемесячные чаевые пока являются разовыми заказами; автосписаний нет.
- Продажа цифровых услуг внутри Telegram может подпадать под требование Telegram Stars. Проверь актуальные правила Telegram и не включай несовместимые способы оплаты в Telegram checkout.

## Локальный запуск
```bash
python -m venv .venv
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
