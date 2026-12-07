import { useCallback, useState } from 'react';
import {
  ClientRoomLane,
  getBotChatFallbackUrl,
  markLeadershipFeatureSeen,
  openChatImmediately,
  readTelegramInitData,
  requestClientRoom,
} from '../lib/clientChat';

interface UseClientRoomOptions {
  initData?: string;
  onHapticImpact: (style?: 'light' | 'medium' | 'heavy') => void;
  onHapticSuccess: () => void;
  onToast: (message: string) => void;
}

export function useClientRoom({
  initData: initDataProp,
  onHapticImpact,
  onHapticSuccess,
  onToast,
}: UseClientRoomOptions) {
  const [loadingLane, setLoadingLane] = useState<ClientRoomLane | null>(null);

  const openRoom = useCallback(
    async (lane: ClientRoomLane) => {
      const initData = initDataProp || readTelegramInitData();
      onHapticImpact('medium');
      setLoadingLane(lane);
      try {
        const result = await requestClientRoom(lane, initData);
        if (!result.ok) {
          const fallback = getBotChatFallbackUrl();
          if (fallback && openChatImmediately(fallback)) {
            markLeadershipFeatureSeen();
            onHapticSuccess();
            onToast(result.message || 'Перейдите в чат с ботом СДВ.');
            return;
          }
          onHapticImpact('heavy');
          onToast(
            result.message ||
              'Не удалось открыть чат. Найдите бота СДВ в Telegram и напишите /start.',
          );
          return;
        }

        markLeadershipFeatureSeen();
        const opened = openChatImmediately(result.botUrl);
        if (opened) {
          onHapticSuccess();
          if (result.softHint) {
            onToast(result.softHint);
          }
        } else {
          onHapticImpact('heavy');
          const uname = (import.meta.env.VITE_BOT_USERNAME as string) || 'бота СДВ';
          onToast(`Перейдите в чат @${String(uname).replace(/^@/, '')} в Telegram.`);
        }
      } finally {
        setLoadingLane(null);
      }
    },
    [initDataProp, onHapticImpact, onHapticSuccess, onToast],
  );

  return { openRoom, loadingLane };
}