import React from 'react';
import { motion } from 'framer-motion';
import { Cpu, Briefcase, Users, ExternalLink, Loader2, Handshake, Paperclip } from 'lucide-react';
import { ClientRoomLane } from '../lib/clientChat';
import { useClientRoom } from '../hooks/useClientRoom';

interface DirectLeadershipContactProps {
  initData?: string;
  onHapticImpact: (style?: 'light' | 'medium' | 'heavy') => void;
  onHapticSuccess: () => void;
  onToast: (message: string) => void;
  showPartnerLane?: boolean;
}

const CARDS: {
  id: ClientRoomLane;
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
  {
    id: 'partner',
    title: 'Партнёрство B2B',
    subtitle: 'Для архитекторов и дизайнеров — отдельная ветка у руководства',
    action: 'Перейти в чат',
    icon: Handshake,
  },
];

export const DirectLeadershipContact: React.FC<DirectLeadershipContactProps> = ({
  initData,
  onHapticImpact,
  onHapticSuccess,
  onToast,
  showPartnerLane = true,
}) => {
  const { openRoom, loadingLane } = useClientRoom({
    initData,
    onHapticImpact,
    onHapticSuccess,
    onToast,
  });

  const cards = showPartnerLane ? CARDS : CARDS.filter((c) => c.id !== 'partner');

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

      <div className="rounded-2xl border border-[#C8A97E]/25 bg-[#C8A97E]/5 px-3 py-2.5 flex items-start gap-2">
        <Paperclip className="w-4 h-4 text-[#C8A97E] shrink-0 mt-0.5" />
        <div className="text-[11px] text-[#8E95A2] leading-relaxed space-y-1.5">
          <p>
            У <strong className="text-[#F5F5F7]">техдиректора</strong> и{' '}
            <strong className="text-[#F5F5F7]">гендиректора</strong> —{' '}
            <strong className="text-[#F5F5F7]">разные каналы</strong>. Нажимайте нужную карточку.
          </p>
          <p>
            В открывшемся чате с ботом внизу экрана: слева{' '}
            <strong className="text-[#F5F5F7]">скрепка 📎</strong> — прикрепить фото, план или PDF;
            справа от скрепки — поле, где вы пишете сообщение и отправляете его.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-2.5">
        {cards.map((card) => {
          const Icon = card.icon;
          const busy = loadingLane === card.id;
          return (
            <motion.button
              key={card.id}
              type="button"
              disabled={busy}
              whileTap={{ scale: busy ? 1 : 0.98 }}
              onClick={() => openRoom(card.id)}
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