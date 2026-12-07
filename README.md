# СДВ Инжиниринг — Telegram Mini App + Бот (aiogram 3)

## Структура архива
- `frontend/` — Telegram Mini App (React + TypeScript + Tailwind CSS + Framer Motion)
- `backend/` — Telegram-бот на Python (aiogram 3 + aiohttp: `/api/lead`, `/api/client-room`, `/api/direct-message`)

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
# Заполните BOT_TOKEN, WEBAPP_URL, STAFF_FORUM_CHAT_ID, BOT_USERNAME в .env
pip install -r requirements.txt
python bot.py
```

### API
- `POST /api/lead` — заявки из Mini App (как раньше)
- `POST /api/client-room` — персональный чат на клиента (`initData` + `lane`: `cto` | `ceo`) → `{ botUrl }`
- `POST /api/direct-message` — (устар.) одноразовое сообщение в ЛС руководству

## Персональные чаты и сохранение привязок (Render Free)

Привязка `user_id ↔ message_thread_id` хранится в `client_rooms.json` и **дублируется** в закреплённом файле `client_rooms_backup.json` в теме **General** staff-форума (маркер `#SDW_ROOMS_DB`). При старте бот восстанавливает данные из закреплённого файла.

Если файл открепили — ответ сотрудника в ветке с названием вида `Имя · Техдиректор [123456789]` восстанавливает связку по ID в квадратных скобках.

### Права бота в staff-форуме (администратор)
- Отправка сообщений
- Управление темами (Manage Topics)
- Закрепление сообщений (Pin Messages)
- Удаление сообщений (желательно — чтобы убирать старую копию бэкапа при обновлении)