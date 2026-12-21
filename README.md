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
4. В Environment добавь BOT_TOKEN, ADMIN_IDS, PUBLIC_BASE_URL, CRYPTOPAY_TOKEN и XROCKET_TOKEN (последние два по необходимости).
5. Нажми Deploy и проверь https://ИМЯ.onrender.com/health.
6. В @BotFather настрой Mini App URL на https://ИМЯ.onrender.com.
7. Отправь боту /start.

FastAPI обслуживает Mini App, а aiogram запускает polling в фоне в том же Web Service. Не запускай второй экземпляр polling параллельно.

## Production caveats
- Бесплатная файловая система Render эфемерная: SQLite может сброситься при redeploy/restart. Для постоянных заказов добавь Persistent Disk и задай DATABASE_PATH=/var/data/vpnrobot.sqlite3 либо подключи PostgreSQL.
- VPN provisioning пока заглушка: после ручного подтверждения заказа выдаётся DEMO-ключ, не рабочая VPN-конфигурация. Подключи свой VPN control plane в app/bot.py.
- Webhook endpoints только сохраняют входящие события. Они НЕ активируют заказ автоматически. Перед автоматической выдачей реализуй официальную проверку подписи webhook, сверку invoice ID, payload, суммы, валюты и статуса через API провайдера.
- xRocket invoice amount передаётся в выбранной валюте. Для корректного расчёта TON/USDT нужно задать тариф/курс в соответствующей валюте, а не считать рубли эквивалентом криптовалюты.
- Ежедневные и ежемесячные чаевые пока являются разовыми заказами; автосписаний нет.
- Продажа цифровых услуг внутри Telegram может подпадать под требование Telegram Stars. Проверь актуальные правила Telegram и не включай несовместимые способы оплаты в Telegram checkout.

## Локальный запуск
```bash
python -m venv .venv
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
