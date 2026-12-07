import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Cpu, Briefcase, X, CheckCircle2, MessageSquare } from 'lucide-react';

const API_URL = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '');

type Recipient = 'cto' | 'ceo';

interface DirectLeadershipContactProps {
  onHapticImpact: (style?: 'light' | 'medium' | 'heavy') => void;
  onHapticSuccess: () => void;
  onToast: (message: string) => void;
}

const CARDS: {
  id: Recipient;
  title: string;
  subtitle: string;
  icon: React.ComponentType<{ className?: string }>;
}[] = [
  {
    id: 'cto',
    title: 'Технический директор',
    subtitle: 'Инженерные решения, проект, монтаж и сложные узлы',
    icon: Cpu,
  },
  {
    id: 'ceo',
    title: 'Генеральный директор',
    subtitle: 'Стратегия, партнёрство и ключевые решения по объекту',
    icon: Briefcase,
  },
];

export const DirectLeadershipContact: React.FC<DirectLeadershipContactProps> = ({
  onHapticImpact,
  onHapticSuccess,
  onToast,
}) => {
  const [activeRecipient, setActiveRecipient] = useState<Recipient | null>(null);
  const [phone, setPhone] = useState('');
  const [message, setMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);

  const openSheet = (id: Recipient) => {
    onHapticImpact('medium');
    setActiveRecipient(id);
    setPhone('');
    setMessage('');
    setSubmitted(false);
  };

  const closeSheet = () => {
    onHapticImpact('light');
    setActiveRecipient(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const text = message.trim();
    if (!text) {
      onHapticImpact('heavy');
      onToast('Введите сообщение');
      return;
    }
    if (!API_URL) {
      onToast('API не настроен (VITE_API_URL)');
      return;
    }
    const initData = window.Telegram?.WebApp?.initData ?? '';
    if (!initData) {
      onToast('Откройте из Telegram для отправки');
      return;
    }

    setSubmitting(true);
    onHapticImpact('light');
    try {
      const res = await fetch(`${API_URL}/api/direct-message`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          recipient: activeRecipient,
          phone: phone.trim() || null,
          message: text,
          initData,
        }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error((err as { error?: string }).error || `HTTP ${res.status}`);
      }
      onHapticSuccess();
      setSubmitted(true);
    } catch (err) {
      onHapticImpact('heavy');
      onToast(err instanceof Error ? err.message : 'Ошибка отправки');
    } finally {
      setSubmitting(false);
    }
  };

  const activeCard = CARDS.find((c) => c.id === activeRecipient);

  return (
    <>
      <section className="space-y-3">
        <div>
          <h2 className="text-base font-extrabold text-[#F5F5F7]">Прямая связь с руководством</h2>
          <p className="text-[11px] text-[#8E95A2] mt-1 leading-relaxed">
            Личное сообщение техдиректору или генеральному директору — ответ в приоритетном порядке.
          </p>
        </div>
        <div className="grid grid-cols-1 gap-2.5">
          {CARDS.map((card) => {
            const Icon = card.icon;
            return (
              <motion.button
                key={card.id}
                type="button"
                whileTap={{ scale: 0.98 }}
                onClick={() => openSheet(card.id)}
                className="glass-card rounded-2xl p-4 text-left border border-white/[0.06] active:border-[#C8A97E]/35"
              >
                <div className="flex items-start gap-3">
                  <div className="w-10 h-10 rounded-2xl bg-[#C8A97E]/15 border border-[#C8A97E]/30 flex items-center justify-center text-[#C8A97E] shrink-0">
                    <Icon className="w-5 h-5" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <h3 className="text-sm font-extrabold text-[#F5F5F7]">{card.title}</h3>
                    <p className="text-[11px] text-[#8E95A2] mt-1 leading-snug">{card.subtitle}</p>
                  </div>
                  <MessageSquare className="w-4 h-4 text-[#C8A97E] shrink-0 mt-1" />
                </div>
              </motion.button>
            );
          })}
        </div>
      </section>

      <AnimatePresence>
        {activeRecipient && activeCard && (
          <div className="fixed inset-0 z-[55] flex items-end justify-center">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={closeSheet}
              className="absolute inset-0 bg-black/75 backdrop-blur-sm"
            />
            <motion.div
              initial={{ y: '100%' }}
              animate={{ y: 0 }}
              exit={{ y: '100%' }}
              transition={{ type: 'spring', stiffness: 360, damping: 34 }}
              className="relative z-10 w-full max-w-md max-h-[85vh] overflow-y-auto rounded-t-[30px] bg-[#12151A] border-t border-white/10 px-5 pt-3 pb-[calc(env(safe-area-inset-bottom,0px)+1.5rem)]"
            >
              <div className="mx-auto w-10 h-1 rounded-full bg-white/20 mb-4" />

              {submitted ? (
                <motion.div
                  initial={{ opacity: 0, scale: 0.94 }}
                  animate={{ opacity: 1, scale: 1 }}
                  className="py-8 text-center space-y-4"
                >
                  <div className="mx-auto w-16 h-16 rounded-full bg-[#C8A97E]/15 border border-[#C8A97E]/40 flex items-center justify-center text-[#C8A97E]">
                    <CheckCircle2 className="w-8 h-8" />
                  </div>
                  <h3 className="text-xl font-extrabold text-[#F5F5F7]">Сообщение отправлено</h3>
                  <p className="text-sm text-[#8E95A2] leading-relaxed px-2">
                    {activeCard.title} получит ваше обращение в Telegram.
                  </p>
                  <button
                    type="button"
                    onClick={closeSheet}
                    className="w-full py-3.5 rounded-2xl bg-[#C8A97E] text-[#0B0D10] font-bold text-sm"
                  >
                    Готово
                  </button>
                </motion.div>
              ) : (
                <form onSubmit={handleSubmit} className="space-y-4">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="text-[10px] font-bold uppercase tracking-[0.12em] text-[#C8A97E]">
                        Прямая связь
                      </p>
                      <h3 className="text-lg font-extrabold text-[#F5F5F7]">{activeCard.title}</h3>
                    </div>
                    <button
                      type="button"
                      onClick={closeSheet}
                      className="w-8 h-8 rounded-full bg-white/[0.06] flex items-center justify-center text-[#8E95A2]"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>

                  <div>
                    <label className="block text-[11px] font-semibold text-[#8E95A2] mb-1.5">
                      Телефон (необязательно)
                    </label>
                    <input
                      type="tel"
                      value={phone}
                      onChange={(e) => setPhone(e.target.value)}
                      placeholder="+7 (___) ___-__-__"
                      className="w-full px-3.5 py-3 rounded-2xl bg-white/[0.04] border border-white/[0.08] text-sm text-[#F5F5F7] placeholder:text-[#8E95A2]/60 outline-none focus:border-[#C8A97E]/50"
                    />
                  </div>

                  <div>
                    <label className="block text-[11px] font-semibold text-[#8E95A2] mb-1.5">
                      Сообщение <span className="text-[#C8A97E]">*</span>
                    </label>
                    <textarea
                      required
                      rows={5}
                      value={message}
                      onChange={(e) => setMessage(e.target.value)}
                      placeholder="Кратко опишите вопрос или запрос к руководству…"
                      className="w-full px-3.5 py-3 rounded-2xl bg-white/[0.04] border border-white/[0.08] text-sm text-[#F5F5F7] placeholder:text-[#8E95A2]/60 outline-none focus:border-[#C8A97E]/50 resize-none"
                    />
                  </div>

                  <button
                    type="submit"
                    disabled={submitting}
                    className="w-full py-3.5 rounded-2xl bg-[#C8A97E] text-[#0B0D10] font-extrabold text-sm disabled:opacity-60 active:scale-[0.98] transition-transform"
                  >
                    {submitting ? 'Отправка…' : 'Отправить'}
                  </button>
                </form>
              )}
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </>
  );
};