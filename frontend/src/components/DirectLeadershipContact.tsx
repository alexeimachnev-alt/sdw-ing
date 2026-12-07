import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Cpu, Briefcase, Users, ExternalLink, Loader2 } from 'lucide-react';
import { useTelegram } from '../hooks/useTelegram';
import { getApiBaseUrl } from '../lib/apiUrl';

type Recipient = 'cto' | 'ceo';

const API_URL = getApiBaseUrl();
const REQUEST_TIMEOUT_MS = 90_000;

function readTelegramInitData(): string {
  if (typeof window === 'undefined') return '';
  return window.Telegram?.WebApp?.initData?.trim() || '';
}

function openChatImmediately(url: string): void {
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

interface DirectLeadershipContactProps {
  initData?: string;
  onHapticImpact: (style?: 'light' | 'medium' | 'heavy') => void;
  onHapticSuccess: () => void;
  onToast: (message: string) => void;
  openTelegramLink?: (url: string) => void;
}

const CARDS: {
  id: Recipient;
  title: string;
  subtitle: string;
  action: string;
  icon: React.ComponentType<{ className?: string }>;
}[] = [
  {
    id: 'cto',
    title: 'Технический директор',
    subtitle: 'Персональный канал — только вы и команда СДВ (инженерный блок)',
    action: 'Перейти в чат',
    icon: Cpu,
  },
  {
    id: 'ceo',
    title: 'Генеральный директор',
    subtitle: 'Персональный канал — стратегия, партнёрство, ключевые решения',
    action: 'Перейти в чат',
    icon: Briefcase,
  },
];

export const DirectLeadershipContact: React.FC<DirectLeadershipContactProps> = ({
  initData: initDataProp,
  onHapticImpact,
  onHapticSuccess,
  onToast,
  openTelegramLink: openTelegramLinkProp,
}) => {
  const { openTelegramLink: openLinkFromHook } = useTelegram();
  const initData = initDataProp || readTelegramInitData();
  const openTelegramLink = openTelegramLinkProp ?? openLinkFromHook ?? openChatImmediately;

  const [loadingId, setLoadingId] = useState<Recipient | null>(null);

  const openPersonalRoom = async (role: Recipient) => {
    if (!API_URL) {
      onHapticImpact('heavy');
      onToast('Настройте VITE_API_URL на бэкенд и пересоберите фронт');
      return;
    }
    if (!initData) {
      onHapticImpact('heavy');
      onToast('Откройте приложение из Telegram — нужна авторизация');
      return;
    }

    onHapticImpact('medium');
    setLoadingId(role);
    const target = `${API_URL}/api/client-room`;

    try {
      const res = await fetch(target, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ initData, lane: role }),
        signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
      });
      const bodyText = await res.text();
      let data: { botUrl?: string; error?: string } = {};
      try {
        data = bodyText ? (JSON.parse(bodyText) as typeof data) : {};
      } catch {
        onHapticImpact('heavy');
        onToast(
          `Сервер ответил не JSON (${res.status}). Проверьте URL API и деплой бэкенда.`,
        );
        return;
      }
      if (!res.ok || !data.botUrl) {
        onHapticImpact('heavy');
        onToast(data.error || `Ошибка API ${res.status}. Задеплоен ли бэкенд с /api/client-room?`);
        return;
      }
      onHapticSuccess();
      openChatImmediately(data.botUrl);
    } catch (err) {
      onHapticImpact('heavy');
      const reason = err instanceof Error ? err.message : String(err);
      if (reason.includes('timeout') || reason.includes('Timeout')) {
        onToast('Сервер долго просыпается (Render). Подождите 1 мин и нажмите снова.');
      } else {
        onToast(`Нет связи с API: ${API_URL}. ${reason}`);
      }
    } finally {
      setLoadingId(null);
    }
  };

  return (
    <section className="space-y-3">
      <div className="flex items-start gap-2">
        <Users className="w-4 h-4 text-[#C8A97E] mt-0.5 shrink-0" />
        <div>
          <h2 className="text-base font-extrabold text-[#F5F5F7]">Прямая связь с руководством</h2>
          <p className="text-[11px] text-[#8E95A2] mt-1 leading-relaxed">
            У каждого клиента свой{' '}
            <strong className="text-[#F5F5F7] font-semibold">отдельный чат</strong> с ботом — другие
            заказчики его не видят. Сообщения попадают в закрытую рабочую ветку для руководства.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-2.5">
        {CARDS.map((card) => {
          const Icon = card.icon;
          const busy = loadingId === card.id;
          return (
            <motion.button
              key={card.id}
              type="button"
              disabled={busy}
              whileTap={{ scale: busy ? 1 : 0.98 }}
              onClick={() => openPersonalRoom(card.id)}
              className="glass-card rounded-2xl p-4 text-left border border-white/[0.06] active:border-[#C8A97E]/35 disabled:opacity-70"
            >
              <div className="flex items-start gap-3">
                <div className="w-10 h-10 rounded-2xl bg-[#C8A97E]/15 border border-[#C8A97E]/30 flex items-center justify-center text-[#C8A97E] shrink-0">
                  <Icon className="w-5 h-5" />
                </div>
                <div className="min-w-0 flex-1">
                  <h3 className="text-sm font-extrabold text-[#F5F5F7]">{card.title}</h3>
                  <p className="text-[11px] text-[#8E95A2] mt-1 leading-snug">{card.subtitle}</p>
                  <span className="inline-flex items-center gap-1 mt-2.5 text-[11px] font-bold text-[#C8A97E]">
                    {busy ? (
                      <>
                        <Loader2 className="w-3.5 h-3.5 animate-spin" />
                        Подготовка чата…
                      </>
                    ) : (
                      <>
                        {card.action}
                        <ExternalLink className="w-3.5 h-3.5" />
                      </>
                    )}
                  </span>
                </div>
              </div>
            </motion.button>
          );
        })}
      </div>
    </section>
  );
};