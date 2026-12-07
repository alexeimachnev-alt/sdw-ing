import React from 'react';
import { motion } from 'framer-motion';
import { Cpu, Briefcase, Users, ExternalLink } from 'lucide-react';
import { leadershipChatUrl } from '../data/sdvData';

type Recipient = 'cto' | 'ceo';

interface DirectLeadershipContactProps {
  onHapticImpact: (style?: 'light' | 'medium' | 'heavy') => void;
  onHapticSuccess: () => void;
  onToast: (message: string) => void;
  openTelegramLink: (url: string) => void;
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
    subtitle: 'Групповой чат с инженерным руководством — проект, монтаж, узлы',
    action: 'Открыть чат (техблок)',
    icon: Cpu,
  },
  {
    id: 'ceo',
    title: 'Генеральный директор',
    subtitle: 'Групповой чат с руководством — стратегия, партнёрство, ключевые решения',
    action: 'Открыть чат (руководство)',
    icon: Briefcase,
  },
];

function isPlaceholderUrl(url: string): boolean {
  return url.includes('Replace') || url.includes('REPLACE');
}

export const DirectLeadershipContact: React.FC<DirectLeadershipContactProps> = ({
  onHapticImpact,
  onHapticSuccess,
  onToast,
  openTelegramLink,
}) => {
  const openGroup = (role: Recipient) => {
    const url = leadershipChatUrl(role);
    if (!url || isPlaceholderUrl(url)) {
      onHapticImpact('heavy');
      onToast('Укажите ссылку на группу в VITE_TG_GROUP_* и пересоберите фронт');
      return;
    }
    onHapticImpact('medium');
    onHapticSuccess();
    openTelegramLink(url);
  };

  return (
    <section className="space-y-3">
      <div className="flex items-start gap-2">
        <Users className="w-4 h-4 text-[#C8A97E] mt-0.5 shrink-0" />
        <div>
          <h2 className="text-base font-extrabold text-[#F5F5F7]">Прямая связь с руководством</h2>
          <p className="text-[11px] text-[#8E95A2] mt-1 leading-relaxed">
            Открывается <strong className="text-[#F5F5F7] font-semibold">групповой чат</strong> в Telegram
            (не личные сообщения). Напишите в группе — ответит дежурный из руководства.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-2.5">
        {CARDS.map((card) => {
          const Icon = card.icon;
          return (
            <motion.button
              key={card.id}
              type="button"
              whileTap={{ scale: 0.98 }}
              onClick={() => openGroup(card.id)}
              className="glass-card rounded-2xl p-4 text-left border border-white/[0.06] active:border-[#C8A97E]/35"
            >
              <div className="flex items-start gap-3">
                <div className="w-10 h-10 rounded-2xl bg-[#C8A97E]/15 border border-[#C8A97E]/30 flex items-center justify-center text-[#C8A97E] shrink-0">
                  <Icon className="w-5 h-5" />
                </div>
                <div className="min-w-0 flex-1">
                  <h3 className="text-sm font-extrabold text-[#F5F5F7]">{card.title}</h3>
                  <p className="text-[11px] text-[#8E95A2] mt-1 leading-snug">{card.subtitle}</p>
                  <span className="inline-flex items-center gap-1 mt-2.5 text-[11px] font-bold text-[#C8A97E]">
                    {card.action}
                    <ExternalLink className="w-3.5 h-3.5" />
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