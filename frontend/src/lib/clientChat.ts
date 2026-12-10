import { getApiBaseUrl } from './apiUrl';

export type ClientRoomLane = 'cto' | 'ceo' | 'partner';

const REQUEST_TIMEOUT_MS = 90_000;

export function readTelegramInitData(): string {
  if (typeof window === 'undefined') return '';
  return window.Telegram?.WebApp?.initData?.trim() || '';
}

/** Запасной URL чата, если API вернул ошибку, но комната уже могла создаться. */
export function getBotChatFallbackUrl(): string {
  const raw = (import.meta.env.VITE_BOT_USERNAME as string | undefined)?.trim() || '';
  const username = raw.replace(/^@/, '');
  return username ? `https://t.me/${username}` : '';
}

export function openChatImmediately(url: string): boolean {
  if (!url) return false;
  const tg = window.Telegram?.WebApp;
  try {
    if (tg?.openTelegramLink) {
      tg.openTelegramLink(url);
    } else if (tg?.openLink) {
      tg.openLink(url);
    } else {
      window.open(url, '_blank', 'noopener,noreferrer');
    }
    window.setTimeout(() => {
      try {
        const wapp = tg as { close?: () => void } | undefined;
        wapp?.close?.();
      } catch {
        /* ignore */
      }
    }, 200);
    return true;
  } catch {
    try {
      window.open(url, '_blank', 'noopener,noreferrer');
      return true;
    } catch {
      return false;
    }
  }
}

export type ClientRoomResult =
  | { ok: true; botUrl: string; softHint?: string; laneTitle?: string }
  | { ok: false; message: string; botUrl?: string };

export async function requestClientRoom(
  lane: ClientRoomLane,
  initData: string,
): Promise<ClientRoomResult> {
  const apiUrl = getApiBaseUrl();
  const fallback = getBotChatFallbackUrl();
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
    let data: { botUrl?: string; error?: string; ok?: boolean; laneTitle?: string } = {};
    try {
      data = bodyText ? (JSON.parse(bodyText) as typeof data) : {};
    } catch {
      if (fallback) {
        return {
          ok: true,
          botUrl: fallback,
          softHint: 'Перейдите в чат с ботом — канал уже может быть создан.',
        };
      }
      return {
        ok: false,
        message: `Сервер ответил не JSON (${res.status}). Проверьте URL API и деплой бэкенда.`,
      };
    }

    const botUrl = data.botUrl || fallback;
    const laneTitle = data.laneTitle?.trim();
    if (data.botUrl && res.ok) {
      return { ok: true, botUrl: data.botUrl, laneTitle };
    }
    if (data.botUrl) {
      return {
        ok: true,
        botUrl: data.botUrl,
        laneTitle,
        softHint:
          data.error === 'Room setup failed'
            ? 'Канал создан. Перейдите в чат с ботом и напишите сообщение.'
            : 'Перейдите в чат с ботом СДВ.',
      };
    }
    if (botUrl) {
      return {
        ok: true,
        botUrl,
        softHint: 'Перейдите в чат с ботом — мы открываем диалог.',
      };
    }

    return {
      ok: false,
      message:
        data.error ||
        `Ошибка API ${res.status}. Задеплоен ли бэкенд с /api/client-room?`,
    };
  } catch (err) {
    const reason = err instanceof Error ? err.message : String(err);
    if (fallback) {
      return {
        ok: true,
        botUrl: fallback,
        softHint:
          reason.includes('timeout') || reason.includes('Timeout')
            ? 'Сервер просыпается. Перейдите в чат с ботом и повторите позже при необходимости.'
            : 'Нет ответа API. Перейдите в чат с ботом — канал мог уже создаться.',
      };
    }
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