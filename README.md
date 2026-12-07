# СДВ Инжиниринг — Telegram Mini App + Бот (aiogram 3)

## Структура архива
- `frontend/` — Telegram Mini App (React + TypeScript + Tailwind CSS + Framer Motion)
- `backend/` — Telegram-бот на Python (aiogram 3 + aiohttp: `/api/lead`, `/api/direct-message`)

## Быстрый запуск локально

### 1. Фронтенд
```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

### 2. Бэкенд
```bash
cd backend
cp .env.example .env
# Заполните BOT_TOKEN, WEBAPP_URL, CTO_CHAT_ID, CEO_CHAT_ID в .env
pip install -r requirements.txt
python bot.py
```

### API
- `POST /api/lead` — заявки из Mini App (как раньше)
- `POST /api/direct-message` — прямая связь с руководством (`initData` + `recipient`: `cto` | `ceo`)
