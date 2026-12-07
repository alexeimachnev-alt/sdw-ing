import React, { useMemo } from 'react';
import { ClipboardList } from 'lucide-react';
import { formatLeadDate, getLeadHistory } from '../lib/leadHistory';

export const LeadHistorySection: React.FC = () => {
  const items = useMemo(() => getLeadHistory(), []);

  if (items.length === 0) {
    return (
      <section className="glass-card rounded-2xl p-4 space-y-2">
        <div className="flex items-center gap-2 text-[#C8A97E]">
          <ClipboardList className="w-4 h-4" />
          <h2 className="text-sm font-extrabold text-[#F5F5F7]">Ваши обращения</h2>
        </div>
        <p className="text-[11px] text-[#8E95A2] leading-relaxed">
          После отправки заявок здесь появится краткая история (только на этом устройстве).
        </p>
      </section>
    );
  }

  return (
    <section className="glass-card rounded-2xl p-4 space-y-3">
      <HistoryHeader />
      <ul className="space-y-2">
        {items.map((item) => (
          <li
            key={item.id}
            className="rounded-xl border border-white/[0.06] bg-white/[0.03] px-3 py-2.5"
          >
            <p className="text-xs font-bold text-[#F5F5F7] leading-snug">{item.title}</p>
            <p className="text-[10px] text-[#8E95A2] mt-1">{formatLeadDate(item.at)} • принято</p>
          </li>
        ))}
      </ul>
    </section>
  );
};

function HistoryHeader() {
  return (
    <div className="flex items-center gap-2 text-[#C8A97E]">
      <ClipboardList className="w-4 h-4" />
      <h2 className="text-sm font-extrabold text-[#F5F5F7]">Ваши обращения</h2>
    </div>
  );
}