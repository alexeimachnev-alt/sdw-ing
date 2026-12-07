import { getApiBaseUrl } from './apiUrl';

export type ClientRoomLane = 'cto' | 'ceo' | 'partner';

const REQUEST_TIMEOUT_MS = 90_000;

export function readTelegramInitData(): string {
  if (typeof window === 'undefined') return '';
  return window.Telegram?.WebApp?.initData?.trim() || '';
}

export function openChatImmediately(url: string): void {
  if (!url) return;
  const tg = window.Telegram?.WebApp;
  try {
    if (tg?.openTelegramLink) {
      tg.openTelegramLink(url);
    } else {
      tg?.openLink?.(url);
    }
  } catch {
    window.open(url, '_blank', 'noopener,noreferrer');
  }
  window.setTimeout(() => {
    try {
      const wapp = tg as { close?: () => void } | undefined;
      wapp?.close?.();
    } catch {
      /* Mini App may already be hidden */
    }
  }, 200);
}

export async function requestClientRoom(
  lane: ClientRoomLane,
  initData: string,
): Promise<{ ok: true; botUrl: string } | { ok: false; message: string }> {
  const apiUrl = getApiBaseUrl();
  if (!apiUrl) {
    return { ok: false, message: 'Настройте VITE_API_URL на бэкенд и пересоберите фронт' };
  }
  if (!initData) {
    return { ok: false, message: 'Откройте приложение из Telegram — нужна авторизация' };
  }

  const target = `${apiUrl}/api/client-room`;
  try {
    const res = await fetch(target, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ initData, lane }),
      signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
    });
    const bodyText = await res.text();
    let data: { botUrl?: string; error?: string } = {};
    try {
      data = bodyText ? (JSON.parse(bodyText) as typeof data) : {};
    } catch {
      return {
        ok: false,
        message: `Сервер ответил не JSON (${res.status}). Проверьте URL API и деплой бэкенда.`,
      };
    }
    if (!res.ok || !data.botUrl) {
      return {
        ok: false,
        message: data.error || `Ошибка API ${res.status}. Задеплоен ли бэкенд с /api/client-room?`,
      };
    }
    return { ok: true, botUrl: data.botUrl };
  } catch (err) {
    const reason = err instanceof Error ? err.message : String(err);
    if (reason.includes('timeout') || reason.includes('Timeout')) {
      return { ok: false, message: 'Сервер долго просыпается (Render). Подождите 1 мин и нажмите снова.' };
    }
    return { ok: false, message: `Нет связи с API: ${apiUrl}. ${reason}` };
  }
}

export const LEADERSHIP_SEEN_KEY = 'sdv_leadership_seen';

export function markLeadershipFeatureSeen(): void {
  try {
    sessionStorage.setItem(LEADERSHIP_SEEN_KEY, '1');
  } catch {
    /* ignore */
  }
}

export function isLeadershipFeatureNew(): boolean {
  try {
    return sessionStorage.getItem(LEADERSHIP_SEEN_KEY) !== '1';
  } catch {
    return true;
  }
}