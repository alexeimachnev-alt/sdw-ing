# Деплой СДВ Mini App (Render)

## 1. GitHub (код)

```bash
cd sdw-ing
git add backend frontend README.md DEPLOY.md .gitignore render.yaml scripts
git commit -m "Персистентность client_rooms: бэкап в Telegram + восстановление из топика"
git push origin main
```

После push Render подхватит `main` (если сервисы уже привязаны к репо).

**Если push с Mac не пускает:** Terminal в папке проекта → `git push` (логин GitHub).

## 2. Бэкенд на Render (`sdw-ing-api`)

**Root directory:** `backend`  
**Start:** `python bot.py`  
**Build:** `pip install -r requirements.txt`

Переменные в Dashboard → Environment:

| Переменная | Назначение |
|------------|------------|
| `BOT_TOKEN` | Токен бота |
| `WEBAPP_URL` | HTTPS URL Mini App (без `/` в конце) |
| `RENDER_EXTERNAL_URL` | Публичный URL этого сервиса |
| `ADMIN_CHAT_ID` | Заявки с `/api/lead` |
| `CTO_CHAT_ID` | 551209811 (для `/api/direct-message`) |
| `CEO_CHAT_ID` | 447208738 (для `/api/direct-message`) |
| `STAFF_FORUM_CHAT_ID` | ID закрытой **форум**-группы staff |
| `BOT_USERNAME` | username бота без `@` |
| `CLIENT_ROOMS_DB` | опционально, по умолчанию `client_rooms.json` |
| `PORT` | 8080 (Render подставит сам) |

### Форум-группа и права бота

1. Супергруппа с включёнными **Темами (Forum)**.
2. Бот — **администратор** с правами:
   - **Отправка сообщений**
   - **Управление темами** (Manage Topics)
   - **Закрепление сообщений** (Pin Messages)
   - **Удаление сообщений** (рекомендуется — ротация старого файла бэкапа)
3. `STAFF_FORUM_CHAT_ID` = `-100…` (ID группы).
4. После первого создания комнаты клиента в **General** появится (и закрепится) документ `client_rooms_backup.json` с подписью `#SDW_ROOMS_DB` — **не удалять и не откреплять**.

### Персистентность без Persistent Disk

- Каждое создание/обновление комнаты → запись в `client_rooms.json` + обновление закреплённого JSON в General (`edit_message_media` или новый файл).
- При **каждом старте** бота → `get_chat`: если в `pinned_message` есть бэкап, он скачивается и сливается с локальным файлом.
- Резерв: ответ в ветке с `[telegram_user_id]` в названии восстанавливает привязку.

После push в `main` → **Manual Deploy**.

Проверка: `GET https://ВАШ-БЭКЕНД/health`

## 3. Фронт (Render Static)

| Переменная | Назначение |
|------------|------------|
| `VITE_API_URL` | **Полный** URL **бэкенда**: `https://имя-api.onrender.com` (не фронт!) После смены — **пересборка** фронта. |

**Build:** `npm ci && npm run build` · **Publish:** `dist`

В **BotFather** → Web App URL = `WEBAPP_URL`.

## 4. Проверка фичи

1. Mini App → **О СДВ** → персональный чат → сообщение клиента → ветка в форуме.
2. Ответ в ветке → ЛС клиента.
3. **Manual Deploy** бэкенда → повторить ответ в **старой** ветке без повторного нажатия в Mini App (привязка должна сохраниться).
4. В General — закреплённый `client_rooms_backup.json` с `#SDW_ROOMS_DB`.