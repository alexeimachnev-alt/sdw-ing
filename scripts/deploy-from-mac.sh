#!/usr/bin/env bash
# Деплой СДВ с Mac: push в GitHub (Render бэкенд) + сборка и gh-pages (фронт).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

export VITE_API_URL="${VITE_API_URL:-https://sdw-ing.onrender.com}"
export VITE_BOT_USERNAME="${VITE_BOT_USERNAME:-SDWIngBot}"

echo "→ Git push main (Render: sdw-ing — бэкенд)"
git push origin main

echo "→ GitHub Pages (ветка gh-pages)"
bash "$ROOT/scripts/deploy-github-pages.sh"

cat <<EOF

Готово.

1) Render: https://dashboard.render.com — сервис sdw-ing → Deploys → дождаться Live (или Manual Deploy).
   Проверка: curl -s https://sdw-ing.onrender.com/health

2) GitHub Pages (если ещё не включены):
   https://github.com/alexeimachnev-alt/sdw-ing/settings/pages
   → Source: branch gh-pages / root
   URL фронта: https://alexeimachnev-alt.github.io/sdw-ing/

3) BotFather → Web App URL = тот же URL, что WEBAPP_URL на Render.
   Render → Environment: WEBAPP_URL без слэша в конце.

EOF