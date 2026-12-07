# Деплой СДВ Mini App (Render)

## 1. GitHub (код)

```bash
cd sdw-ing
git add backend frontend README.md DEPLOY.md .gitignore scripts
git commit -m "Прямая связь с руководством + /api/direct-message"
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
| `CTO_CHAT_ID` | 551209811 |
| `CEO_CHAT_ID` | 447208738 |
| `PORT` | 8080 (Render подставит сам) |

После push в `main` → **Manual Deploy** или авто-деплой.

Проверка: `GET https://ВАШ-БЭКЕНД/health`

## 3. Фронт (GitHub Pages или Render Static)

```bash
export VITE_API_URL=https://ВАШ-БЭКЕНД.onrender.com
cd frontend && npm ci && npm run build
```

Загрузите содержимое `frontend/dist/` на хостинг статики.  
Или: `./scripts/deploy-github-pages.sh` (нужен `git push` в `gh-pages`).

В **BotFather** → Web App URL = тот же, что `WEBAPP_URL`.

## 4. Проверка фичи

Telegram → бот → Mini App → **О СДВ** → **Прямая связь с руководством** → отправка теста.