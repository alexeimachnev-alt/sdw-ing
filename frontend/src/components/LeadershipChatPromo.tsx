import React from 'react';
import { motion } from 'framer-motion';
import { Loader2, MessageCircle, Shield, ChevronRight } from 'lucide-react';
import { ClientRoomLane } from '../lib/clientChat';
import { useClientRoom } from '../hooks/useClientRoom';

interface LeadershipChatPromoProps {
  onHapticImpact: (style?: 'light' | 'medium' | 'heavy') => void;
  onHapticSuccess: () => void;
  onToast: (message: string) => void;
  onChooseLane?: () => void;
  isNew?: boolean;
  defaultLane?: ClientRoomLane;
  badge?: string;
  title?: string;
  subtitle?: string;
  cta?: string;
  chooseLaneLabel?: string;
  showChooseLane?: boolean;
}

export const LeadershipChatPromo: React.FC<LeadershipChatPromoProps> = ({
  onHapticImpact,
  onHapticSuccess,
  onToast,
  onChooseLane,
  isNew = false,
  defaultLane = 'cto',
  badge = 'Прямая линия руководства',
  title = 'Персональный чат — только вы и команда СДВ',
  subtitle = 'Без общих групп: один клиент — одна закрытая ветка у руководства. Нажмите — сразу откроется чат с ботом.',
  cta = 'Написать руководству сейчас',
  chooseLaneLabel = 'Выбрать: техдиректор или гендиректор',
  showChooseLane = true,
}) => {
  const { openRoom, loadingLane } = useClientRoom({
    onHapticImpact,
    onHapticSuccess,
    onToast,
  });

  const busy = loadingLane === defaultLane;

  return (
    <section className="relative overflow-hidden rounded-3xl border border-[#C8A97E]/35 bg-gradient-to-br from-[#1A1510] via-[#141820] to-[#101318] p-5 space-y-3 shadow-[0_12px_32px_rgba(0,0,0,0.35)]">
      <div className="absolute -right-8 -top-8 h-28 w-28 rounded-full bg-[#C8A97E]/10 blur-2xl pointer-events-none" />
      <div className="relative flex items-start justify-between gap-3">
        <div className="space-y-2">
          <div className="inline-flex items-center gap-1.5 rounded-full bg-[#C8A97E]/15 border border-[#C8A97E]/35 px-2.5 py-1">
            {isNew && (
              <span className="text-[9px] font-extrabold uppercase tracking-wider text-[#0B0D10] bg-[#C8A97E] px-1.5 py-0.5 rounded-md">
                Новое
              </span>
            )}
            <MessageCircle className="w-3 h-3 text-[#C8A97E]" />
            <span className="text-[10px] font-bold text-[#C8A97E]">{badge}</span>
          </div>
          <h2 className="text-[17px] font-extrabold text-[#F5F5F7] leading-snug">{title}</h2>
          <p className="text-[11px] text-[#8E95A2] leading-relaxed">{subtitle}</p>
        </div>
        <Shield className="w-9 h-9 text-[#C8A97E]/50 shrink-0" />
      </div>

      <motion.button
        type="button"
        disabled={busy}
        whileTap={{ scale: busy ? 1 : 0.98 }}
        onClick={() => openRoom(defaultLane)}
        className="relative z-10 w-full py-3.5 rounded-2xl bg-[#C8A97E] text-[#0B0D10] font-extrabold text-sm flex items-center justify-center gap-2 disabled:opacity-80"
      >
        {busy ? (
          <>
            <Loader2 className="w-4 h-4 animate-spin" />
            Подключаем чат…
          </>
        ) : (
          <>
            {cta}
            <ChevronRight className="w-4 h-4" />
          </>
        )}
      </motion.button>

      {showChooseLane && onChooseLane && (
        <button
          type="button"
          onClick={() => {
            onHapticImpact('light');
            onChooseLane();
          }}
          className="w-full text-center text-[11px] font-semibold text-[#C8A97E] underline underline-offset-4"
        >
          {chooseLaneLabel}
        </button>
      )}
    </section>
  );
};