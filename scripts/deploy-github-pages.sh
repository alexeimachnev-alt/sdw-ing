#!/usr/bin/env bash
# Сборка Mini App и публикация на GitHub Pages (ветка gh-pages).
# Перед запуском: export VITE_API_URL=https://ВАШ-БЭКЕНД.onrender.com
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ -z "${VITE_API_URL:-}" ]]; then
  echo "Задайте URL бэкенда: export VITE_API_URL=https://..."
  exit 1
fi

cd frontend
npm ci
npm run build
cd "$ROOT"

rm -rf /tmp/sdw-ing-pages
mkdir -p /tmp/sdw-ing-pages
cp -R frontend/dist/* /tmp/sdw-ing-pages/

cd /tmp/sdw-ing-pages
git init -q
git checkout -b gh-pages
git add .
git commit -m "Deploy Mini App $(date +%Y-%m-%d)"
git remote add origin "$(git -C "$ROOT" remote get-url origin)"
git push -f origin gh-pages

echo "Готово. Включите Pages: repo Settings → Pages → branch gh-pages / root"