import React from 'react';
import { Play } from 'lucide-react';
import { MEDIA_URLS } from '../data/sdvData';

interface PromoVideoBlockProps {
  onOpen: (url: string) => void;
  onTap: () => void;
}

export const PromoVideoBlock: React.FC<PromoVideoBlockProps> = ({ onOpen, onTap }) => {
  if (!MEDIA_URLS.promoVideo) return null;

  return (
    <section className="glass-card rounded-2xl overflow-hidden border border-white/[0.06]">
      <div className="p-4 space-y-2">
        <p className="text-[11px] uppercase tracking-[0.12em] text-[#C8A97E] font-semibold">
          Как мы работаем
        </p>
        <h2 className="text-base font-extrabold text-[#F5F5F7]">Коротко о монтаже СДВ</h2>
      </div>
      <button
        type="button"
        onClick={() => {
          onTap();
          onOpen(MEDIA_URLS.promoVideo);
        }}
        className="relative block w-full aspect-video bg-[#0B0D10]"
      >
        <video
          className="w-full h-full object-cover opacity-90"
          src={MEDIA_URLS.promoVideo}
          muted
          playsInline
          preload="metadata"
        />
        <span className="absolute inset-0 flex items-center justify-center bg-black/35">
          <span className="w-14 h-14 rounded-full bg-[#C8A97E]/90 flex items-center justify-center text-[#0B0D10]">
            <Play className="w-7 h-7 ml-0.5" />
          </span>
        </span>
      </button>
    </section>
  );
};